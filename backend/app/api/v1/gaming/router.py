"""Gaming endpoints — stations, sessions, bookings."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from math import ceil
from typing import Literal, Self
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, Query, Request, status
from fastapi.responses import JSONResponse
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)
from sqlalchemy import exists, func, or_, select
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.core.db import SessionDep
from app.core.errors import (
    BusinessRuleError,
    ClientUpgradeRequiredError,
    ConflictError,
    ForbiddenError,
    GamingBillingRepairRequiredError,
    GamingExtensionNotAppliedError,
    GamingLegacyServerSessionNotFoundError,
    GamingLegacyStopOwnerReviewRequiredError,
    GamingSourceShiftClosedError,
    IdempotencyConflict,
    NotFoundError,
)
from app.core.idempotency import check_or_reserve, store_response
from app.core.middleware import parse_client_version_code
from app.core.permissions import has_permission, require_permission, requires
from app.core.pricing_lock import require_pricing_unlock
from app.core.roles import has_owner_role
from app.core.roles import has_owner_role
from app.core.tenant import TenantContext
from app.core.timezone import company_timezone, local_date_bounds_utc, local_today
from app.models import (
    AuditLog,
    Branch,
    Company,
    Customer,
    GamingBooking,
    GamingPackage,
    GamingParticipantSettlement,
    GamingParticipantSettlementLine,
    GamingSession,
    GamingSessionAddon,
    GamingSessionExtension,
    GamingSessionPackageAmendment,
    GamingSessionParticipant,
    GamingVoidAddonLine,
    GamingVoidReceipt,
    IdempotencyKey,
    MenuCategory,
    MenuItem,
    MenuModifier,
    MenuModifierGroup,
    MenuVariant,
    MembershipBenefitReservation,
    Order,
    OrderLine,
    Payment,
    Refund,
    Shift,
    Station,
    Terminal,
    User,
)
from app.models.gaming import GamingPauseEvent
from app.services.audit.events import (
    GAMING_STATION_SERVICE_ACTION,
    GAMING_STATION_TRANSFER_ACTION,
    record_operation,
)
from app.services.customers.deletion_fence import (
    MAX_DIRECTORY_REVISION,
    lock_customer_directory,
    require_current_customer_directory,
)
from app.services.customers.identity import (
    find_unique_gaming_customer_by_phone,
    get_selected_gaming_customer,
    resolve_gaming_customer,
)
from app.services.gaming.billing_mode import (
    has_complete_package_snapshot,
    has_partial_package_snapshot,
    is_package_billed,
    resolved_billing_mode,
)
from app.services.gaming.void import create_retained_addon_order
from app.services.gaming.station_service import (
    latest_station_service,
    recorded_service_at,
    station_service_events,
)
from app.services.gaming.pause_clock import (
    billable_whole_minutes,
    completed_pause_ms,
    duration_ms,
    finish_pause,
    play_elapsed_ms,
    timer_deadline,
)
from app.services.gaming.tariff_catalog import (
    D_COMPANY_GAMING_TARIFF,
    FIXED_TARIFF_STATION_TYPES,
)
from app.services.pos.order_validation import require_operational_order
from app.services.pos.pricing import (
    LineRequest,
    ModifierSelection,
    OrderPricingService,
    _round_to_rupee,
)
from app.services.pos.shift_validation import (
    require_open_operational_shift,
    require_operational_shift_scope,
    require_shift_opener,
)

router = APIRouter()

_MENU_TYPE_FOR_STATION = {"hookah": "hookah", "streaming": "streaming"}
_SESSION_ITEM_LABEL = {
    "ps5": "Gaming Session",
    "vr": "VR Session",
    "simulator": "Simulator Session",
    "projector": "Projector Session",
    "hookah": "Shisha Session",
    "streaming": "Streaming Session",
}
_GAMING_SOURCE_TERMINAL_PURPOSES = frozenset({"gaming", "hybrid"})
# v3.1.7 (Android code 18) and every sampled release through v3.1.30 send
# `started_at` and the server persists that exact validated instant. Older
# actions remain on the generic conservative recovery path.
_REJECTED_START_RECEIPT_MIN_ANDROID_VERSION_CODE = 18
_POS_DESTINATION_TERMINAL_PURPOSES = frozenset({"cafe_pos", "hybrid"})
_VOID_REASON_REQUIRED_AFTER_MS = 30 * 60 * 1_000
_VOID_WITHOUT_USER_REASON = "Voided before 30 minutes; no user reason supplied"
_PS5_30M_AMENDMENT_TARGETS = {
    spec.variant: spec
    for spec in D_COMPANY_GAMING_TARIFF
    if spec.code
    in {"standard-single-session-30m", "standard-dual-session-30m"}
}
_PS5_60M_AMENDMENT_SOURCES = {
    spec.variant: spec
    for spec in D_COMPANY_GAMING_TARIFF
    if spec.code
    in {"standard-single-session-60m", "standard-dual-session-60m"}
}


class StationRead(BaseModel):
    id: UUID
    branch_id: UUID
    code: str
    name: str
    type: str
    rate_per_hour_minor: int
    is_active: bool


class StationCreate(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=100)
    type: str = Field(min_length=1, max_length=20)  # ps5|vr|simulator|projector|hookah|streaming
    rate_per_hour_minor: int = Field(ge=0)
    branch_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=500)


class StationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    rate_per_hour_minor: int | None = Field(default=None, ge=0)
    is_active: bool | None = None
    notes: str | None = Field(default=None, max_length=500)


class SessionStart(BaseModel):
    station_id: UUID
    shift_id: UUID
    customer_id: UUID | None = None
    # Durable native outbox actions capture when the employee tapped Start.
    # Ordinary web/online callers omit this and retain authoritative server
    # receipt time. A supplied value is accepted only with matching offline
    # provenance headers and the same durable action/idempotency identity.
    started_at: datetime | None = None
    customer_name: str | None = Field(default=None, max_length=200)
    customer_phone: str | None = Field(default=None, max_length=20)
    customer_directory_revision: int | None = Field(
        default=None, ge=0, le=MAX_DIRECTORY_REVISION, strict=True
    )
    customer_directory_company_id: UUID | None = None
    # A fixed-price base package (see GET /gaming/packages) — locks in the
    # price immediately and sets timer_minutes from the package's duration.
    # Omit for the legacy open-ended flow (billed by elapsed time at the
    # station's plain hourly rate).
    package_id: UUID | None = None
    # A non-package session is billed from the station's hourly rate. The
    # employee must therefore confirm the exact rate displayed by the client;
    # a rate edited after the screen loaded is a conflict, not a silent reprice.
    expected_rate_per_hour_minor: int | None = Field(default=None, ge=0)
    # Package catalog snapshots are conditionally required when package_id is
    # present. They protect a cached/offline selection from silently accepting
    # a newly edited duration, price, or product variant.
    expected_package_price_minor: int | None = Field(default=None, ge=0)
    expected_package_duration_minutes: int | None = Field(
        default=None, ge=1, le=1440
    )
    expected_package_variant: str | None = Field(default=None, min_length=1, max_length=20)
    # Planned duration in minutes (e.g. a 60-minute PS5 slot). Ignored if
    # package_id is set (the package's own duration wins). Omit for open-ended.
    timer_minutes: int | None = Field(default=None, ge=1, le=1440)
    # Extra controllers/players beyond the package's base mode — only
    # meaningful together with package_id.
    extra_controllers: int = Field(default=0, ge=0, le=8)
    # Code 22+ clients can state the customer-facing player count directly.
    # Older clients continue to send only extra_controllers; the route derives
    # and cross-checks both representations against the selected package.
    player_count: int | None = Field(default=None, ge=1, le=10)

    @field_validator("customer_name", "customer_phone")
    @classmethod
    def normalize_optional_customer_identity(cls, value: str | None) -> str | None:
        normalized = value.strip() if value else ""
        return normalized or None

    @field_validator("expected_package_variant")
    @classmethod
    def normalize_optional_package_variant(cls, value: str | None) -> str | None:
        normalized = value.strip() if value else ""
        return normalized or None

    @model_validator(mode="after")
    def require_relevant_price_snapshot(self) -> Self:
        package_snapshot = (
            self.expected_package_price_minor,
            self.expected_package_duration_minutes,
            self.expected_package_variant,
        )
        if self.package_id is not None and any(value is None for value in package_snapshot):
            raise ValueError(
                "package price, duration, and variant snapshots are required"
            )
        if self.package_id is None and any(
            value is not None for value in package_snapshot
        ):
            raise ValueError("package snapshots require a package_id")
        return self


class SessionTimerUpdate(BaseModel):
    # Minutes from the session's start_at. null clears the timer (open-ended).
    timer_minutes: int | None = Field(default=None, ge=1, le=1440)


class SessionTimerExtend(BaseModel):
    """Conflict-safe relative timer increment for an open-rate session."""

    # Required even when the observed value was JSON null. This makes the
    # caller's read snapshot explicit and lets the server reject stale screens.
    expected_timer_minutes: int | None = Field(ge=1, le=1440)
    additional_minutes: int = Field(ge=1, le=1440)


class SessionTransfer(BaseModel):
    # Compare-and-swap source snapshot. Without this, a stale client that still
    # displays A can unintentionally move a session from C to B after another
    # terminal already completed A -> C.
    expected_source_station_id: UUID
    target_station_id: UUID


class SessionStop(BaseModel):
    # Only offline outbox replays may supply the time at which Stop was tapped.
    # Online/legacy callers omit the body and retain server-receipt behaviour.
    ended_at: datetime | None = None
    # Required once any participant roster event exists. Future offline clients
    # must drain their per-session FIFO outbox before sending Stop.
    expected_participant_revision: int | None = Field(default=None, ge=0)
    # Optional for untouched sessions so deployed clients remain compatible;
    # mandatory after a package amendment.
    expected_billing_revision: int | None = Field(default=None, ge=0)


class SessionParticipantJoin(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_participant_revision: int = Field(ge=0)
    participant_identity_id: UUID | None = None
    customer_id: UUID | None = None
    guest_name: str | None = Field(default=None, min_length=1, max_length=200)
    # Kept for old queued clients. Name + phone is the legacy deliberate
    # "Add new friend" contract and may create a saved customer. Guest-only
    # joins use guest_name without a phone and never create loyalty identity.
    customer_name: str | None = Field(default=None, min_length=1, max_length=200)
    customer_phone: str | None = Field(default=None, min_length=1, max_length=20)
    customer_directory_revision: int | None = Field(default=None, ge=0, le=MAX_DIRECTORY_REVISION, strict=True)
    customer_directory_company_id: UUID | None = None
    occurred_at: datetime | None = None
    play_elapsed_ms: int | None = Field(default=None, ge=0)
    expected_pause_version: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_identity_and_capture(self) -> Self:
        if self.customer_name is not None:
            self.customer_name = self.customer_name.strip() or None
        if self.guest_name is not None:
            self.guest_name = self.guest_name.strip() or None
        if self.customer_phone is not None:
            self.customer_phone = self.customer_phone.strip() or None
        if self.customer_id is not None and (self.customer_name or self.customer_phone):
            raise ValueError("select a saved customer or enter a phone, not both")
        if self.customer_id is not None and self.guest_name:
            raise ValueError("a saved customer and guest name cannot both be supplied")
        captured = self.occurred_at is not None
        if captured != (self.play_elapsed_ms is not None) or captured != (self.expected_pause_version is not None):
            raise ValueError("captured time, play meter, and pause version must be supplied together")
        return self


class SessionParticipantLeave(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_participant_revision: int = Field(ge=0)
    occurred_at: datetime | None = None
    play_elapsed_ms: int | None = Field(default=None, ge=0)
    expected_pause_version: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_capture(self) -> Self:
        captured = self.occurred_at is not None
        if captured != (self.play_elapsed_ms is not None) or captured != (self.expected_pause_version is not None):
            raise ValueError("captured time, play meter, and pause version must be supplied together")
        return self


class SessionParticipantRead(BaseModel):
    id: UUID
    # Old idempotency receipts may predate the stable identity field. Fresh
    # responses always include it; clients fall back to row id while replaying.
    participant_identity_id: UUID | None = None
    customer_id: UUID | None = None
    guest_name: str | None = None
    joined_at: datetime
    joined_play_elapsed_ms: int
    left_at: datetime | None = None
    left_play_elapsed_ms: int | None = None
    join_revision: int
    leave_revision: int | None = None


class SessionParticipantStateRead(BaseModel):
    session_id: UUID
    participant_revision: int
    active_friend_count: int
    current_player_count: int
    max_player_count: int = 4
    participants: list[SessionParticipantRead]


class SessionPauseChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=3, max_length=500)
    expected_pause_version: int = Field(ge=0)

    @field_validator("reason")
    @classmethod
    def meaningful_reason(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Explain the pause in at least 3 characters")
        return value


class SessionRead(BaseModel):
    id: UUID
    station_id: UUID
    shift_id: UUID | None = None
    status: str
    start_at: datetime
    end_at: datetime | None
    timer_minutes: int | None = None
    timer_ends_at: datetime | None = None
    paused_minutes: int = 0
    paused_at: datetime | None = None
    paused_duration_ms: int = 0
    pause_version: int = 0
    last_pause_transition_at: datetime | None = None
    timer_alarm_version: int = 0
    pause_available: bool = False
    billable_minutes: int | None
    amount_minor: int | None
    customer_name: str | None = None
    customer_phone: str | None = None
    customer_id: UUID | None = None
    rate_per_hour_minor: int | None = None
    order_id: UUID | None = None
    retained_addon_order_id: UUID | None = None
    cancel_reason: str | None = None
    cancelled_at: datetime | None = None
    cancelled_by: UUID | None = None
    server_play_elapsed_ms: int | None = None
    void_reason_required: bool = True
    cancellation_receipt_id: UUID | None = None
    cancellation_idempotency_key: str | None = None
    cancellation_request_hash: str | None = None
    # package_id is a nullable catalog reference (ON DELETE SET NULL), not the
    # financial billing-mode source of truth. Package snapshots remain locked
    # on the session after a catalog row is retired or hard-deleted.
    billing_mode: Literal["hourly", "package", "legacy_ambiguous"] = "hourly"
    package_id: UUID | None = None
    package_price_minor_snapshot: int | None = None
    package_duration_minutes_snapshot: int | None = None
    package_variant_snapshot: str | None = None
    package_station_type_snapshot: str | None = None
    package_pricing_tier_snapshot: Literal["standard", "premium"] | None = None
    extra_controllers: int = 0
    participant_revision: int = 0
    billing_revision: int = 0
    effective_package_id: UUID | None = None
    effective_package_price_minor: int | None = None
    effective_package_duration_minutes: int | None = None
    effective_package_variant: str | None = None
    effective_package_station_type: str | None = None
    effective_package_pricing_tier: Literal["standard", "premium"] | None = None

    @model_validator(mode="before")
    @classmethod
    def derive_legacy_billing_mode(cls, value: object) -> object:
        """Keep pre-0038 idempotency response replays backward-compatible."""
        if not isinstance(value, dict):
            return value
        normalized = value
        if "billing_mode" not in value:
            package_evidence = value.get("package_id") is not None or any(
                value.get(field) is not None
                for field in (
                    "package_price_minor_snapshot",
                    "package_duration_minutes_snapshot",
                    "package_variant_snapshot",
                    "package_station_type_snapshot",
                )
            )
            normalized = {
                **normalized,
                "billing_mode": "package" if package_evidence else "hourly",
            }
        # The ORM-side create audit can run before PostgreSQL applies the
        # paused_minutes default. Treat that immutable null snapshot as the
        # model's initial zero value when recovering after key expiry.
        if normalized.get("paused_minutes") is None:
            normalized = {**normalized, "paused_minutes": 0}
        if normalized.get("paused_duration_ms") is None:
            normalized = {
                **normalized,
                "paused_duration_ms": int(normalized.get("paused_minutes") or 0) * 60_000,
            }
        if normalized.get("pause_version") is None:
            normalized = {**normalized, "pause_version": 0}
        if normalized.get("participant_revision") is None:
            normalized = {**normalized, "participant_revision": 0}
        if normalized.get("billing_revision") is None:
            normalized = {**normalized, "billing_revision": 0}
        effective_fallbacks = {
            "effective_package_id": "package_id",
            "effective_package_price_minor": "package_price_minor_snapshot",
            "effective_package_duration_minutes": "package_duration_minutes_snapshot",
            "effective_package_variant": "package_variant_snapshot",
            "effective_package_station_type": "package_station_type_snapshot",
            "effective_package_pricing_tier": "package_pricing_tier_snapshot",
        }
        for effective_field, original_field in effective_fallbacks.items():
            if int(normalized.get("billing_revision") or 0) == 0 and normalized.get(
                effective_field
            ) is None:
                normalized = {
                    **normalized,
                    effective_field: normalized.get(original_field),
                }
        return normalized


class GamingPackageRead(BaseModel):
    id: UUID
    code: str
    station_type: str
    variant: str
    pricing_tier: Literal["standard", "premium"]
    kind: str
    name: str
    duration_minutes: int
    price_minor: int
    included_players: int
    max_players: int


class SessionExtend(BaseModel):
    package_id: UUID
    expected_timer_minutes: int = Field(ge=1, le=1440)
    expected_amount_minor: int = Field(ge=0, le=9_999_999_999)
    expected_package_price_minor: int = Field(ge=0)
    expected_package_duration_minutes: int = Field(ge=1, le=1440)
    expected_package_variant: str = Field(min_length=1, max_length=20)
    expected_billing_revision: int | None = Field(default=None, ge=0)

    @field_validator("expected_package_variant")
    @classmethod
    def normalize_package_variant(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("expected package variant cannot be blank")
        return normalized


class SessionPackageAmend(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_package_id: UUID
    expected_timer_minutes: int = Field(ge=1, le=1440)
    expected_amount_minor: int = Field(ge=0, le=9_999_999_999)
    expected_pause_version: int = Field(ge=0)
    expected_participant_revision: int = Field(ge=0)
    expected_billing_revision: int = Field(ge=0)
    expected_target_price_minor: int = Field(ge=0)
    expected_target_duration_minutes: int = Field(ge=1, le=1440)
    expected_target_variant: str = Field(min_length=1, max_length=20)
    occurred_at: datetime | None = None
    play_elapsed_ms: int | None = Field(default=None, ge=0)

    @field_validator("expected_target_variant")
    @classmethod
    def normalize_target_variant(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("expected target variant cannot be blank")
        return normalized

    @model_validator(mode="after")
    def validate_capture(self) -> Self:
        if (self.occurred_at is None) != (self.play_elapsed_ms is None):
            raise ValueError("captured time and play meter must be supplied together")
        return self


class SessionCancel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str | None = Field(default=None, max_length=500)
    expected_order_id: UUID | None = None
    retained_target_shift_id: UUID | None = None
    expected_participant_revision: int | None = Field(default=None, ge=0, strict=True)
    expected_billing_revision: int | None = Field(default=None, ge=0, strict=True)
    expected_amount_minor: int | None = Field(default=None, ge=0, le=9_999_999_999, strict=True)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class ParticipantVoidOriginal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    station_id: UUID
    shift_id: UUID
    amount_minor: int = Field(ge=0, strict=True)
    billable_minutes: int = Field(ge=0, strict=True)
    timer_minutes: int | None
    start_at: datetime
    end_at: datetime
    participant_revision: int = Field(gt=0, strict=True)
    billing_revision: int = Field(ge=0, strict=True)
    settlement_id: UUID
    settlement_amount_minor: int = Field(ge=0, strict=True)
    settlement_revision: int = Field(gt=0, strict=True)
    settlement_final_play_elapsed_ms: int = Field(ge=0, strict=True)


class ParticipantVoidReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal[1]
    receipt_id: UUID
    idempotency_key: str = Field(min_length=1, max_length=160)
    request_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    request: SessionCancel
    original: ParticipantVoidOriginal
    response: SessionRead


class SessionAddonModifierSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    modifier_id: UUID
    qty: int = Field(default=1, ge=1, le=100)


class SessionAddonCreate(BaseModel):
    """One catalog item consumed during a live Gaming session."""

    model_config = ConfigDict(extra="forbid")

    client_line_id: UUID
    menu_item_id: UUID
    variant_id: UUID | None = None
    modifiers: list[SessionAddonModifierSelection] = Field(
        default_factory=list,
        max_length=50,
    )
    qty: int = Field(ge=1, le=100)
    expected_unit_price_minor: int = Field(ge=0, le=9_999_999_999)
    note: str | None = Field(default=None, max_length=500)

    @field_validator("note")
    @classmethod
    def normalize_note(cls, value: str | None) -> str | None:
        normalized = value.strip() if value else ""
        return normalized or None


class SessionAddonVoid(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 3:
            raise ValueError("void reason must be at least 3 characters")
        return normalized


class SessionAddonRead(BaseModel):
    id: UUID
    gaming_session_id: UUID
    client_line_id: UUID
    menu_item_id: UUID
    menu_item_name: str
    menu_item_type: Literal["food", "drink", "dessert"]
    variant_id: UUID | None
    variant_snapshot: dict | None
    modifiers: list[dict]
    qty: int
    catalog_unit_price_minor: int
    unit_price_minor: int
    line_total_minor: int
    discount_minor: int
    hsn_or_sac: str | None
    tax_rate: float
    taxable_value_minor: int
    cgst_minor: int
    sgst_minor: int
    igst_minor: int
    cess_minor: int
    note: str | None
    created_by: UUID
    created_terminal_id: UUID
    created_at: datetime
    voided_at: datetime | None
    voided_by: UUID | None
    void_reason: str | None


class SessionBillingRepair(BaseModel):
    # Required compare-and-swap snapshot. The normal repair case is explicit
    # JSON null, proving the owner reviewed a row with a missing billed amount.
    expected_amount_minor: int | None = Field(ge=0)
    amount_minor: int = Field(ge=0, le=9_999_999_999)
    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def require_meaningful_reason(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 3:
            raise ValueError("repair reason must be at least 3 characters")
        return normalized


class LegacyPausedSessionResolution(BaseModel):
    """Protected compare-and-swap evidence for an unknowable legacy pause.

    Migration 0068 intentionally does not invent when an already-paused legacy
    session entered its current pause.  These explicit snapshots make the owner
    prove which unresolved row was reviewed before choosing the final financial
    facts that can actually be supported by operational evidence.
    """

    model_config = ConfigDict(extra="forbid")

    expected_status: Literal["paused"]
    expected_paused_at: None = Field(...)
    expected_pause_version: Literal[0]
    expected_end_at: None = Field(...)
    expected_order_id: None = Field(...)
    expected_billable_minutes: None = Field(...)
    expected_paused_duration_ms: int = Field(ge=0)
    expected_amount_minor: int | None = Field(ge=0)
    ended_at: datetime
    billable_minutes: int = Field(ge=0, le=10_000_000)
    amount_minor: int = Field(ge=0, le=9_999_999_999)
    timing_evidence_reviewed: Literal[True]
    reason: str = Field(min_length=3, max_length=500)

    @field_validator("ended_at")
    @classmethod
    def require_ended_at_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("final session time must include a timezone")
        return value.astimezone(timezone.utc)

    @field_validator("reason")
    @classmethod
    def require_meaningful_reason(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 3:
            raise ValueError("resolution reason must be at least 3 characters")
        return normalized


class LegacyOutboxResolution(BaseModel):
    local_action_id: UUID
    station_id: UUID
    # Server shift UUID captured by the durable start action. Legacy rows that
    # genuinely never reached the server may omit it, but recovering an
    # accepted start requires this immutable scope discriminator.
    shift_id: UUID | None = None
    captured_started_at: datetime
    captured_stopped_at: datetime | None = None
    package_id: UUID | None = None
    # Hourly v27 rows retain the exact rate displayed at Start. Package rows
    # are price-locked by package snapshots and must not carry an hourly rate.
    expected_rate_per_hour_minor: int | None = Field(default=None, ge=0)
    resolution: Literal[
        "manual_bill_recorded",
        "confirmed_no_play",
        "server_session_recovered",
    ]
    reference_order_id: UUID | None = None
    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def require_meaningful_reason(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 3:
            raise ValueError("resolution reason must be at least 3 characters")
        return normalized

    @model_validator(mode="after")
    def require_resolution_evidence(self) -> Self:
        if self.package_id is None and self.expected_rate_per_hour_minor is None:
            raise ValueError(
                "hourly legacy recovery requires expected_rate_per_hour_minor"
            )
        if self.package_id is not None and self.expected_rate_per_hour_minor is not None:
            raise ValueError(
                "package legacy recovery must not include expected_rate_per_hour_minor"
            )
        if self.resolution == "manual_bill_recorded" and self.reference_order_id is None:
            raise ValueError("manual_bill_recorded requires reference_order_id")
        if (
            self.resolution == "manual_bill_recorded"
            and self.package_id is None
            and self.captured_stopped_at is None
        ):
            raise ValueError(
                "hourly manual_bill_recorded requires captured_stopped_at"
            )
        if self.resolution == "confirmed_no_play" and self.reference_order_id is not None:
            raise ValueError("confirmed_no_play must not include reference_order_id")
        if (
            self.resolution == "server_session_recovered"
            and self.reference_order_id is not None
        ):
            raise ValueError("server_session_recovered must not include reference_order_id")
        return self


class LegacyOutboxResolutionRead(BaseModel):
    receipt_id: int
    local_action_id: UUID
    station_id: UUID
    branch_id: UUID
    terminal_id: UUID
    package_id: UUID | None
    resolution: Literal[
        "manual_bill_recorded",
        "confirmed_no_play",
        "server_session_recovered",
    ]
    reference_order_id: UUID | None
    server_session: SessionRead | None = None
    resolved_at: datetime


class SessionReconcileToPos(BaseModel):
    target_shift_id: UUID
    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def require_meaningful_reason(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 3:
            raise ValueError("reconciliation reason must be at least 3 characters")
        return normalized


class SessionReconcileToPosRead(BaseModel):
    order_id: UUID
    amount_minor: int
    source_shift_id: UUID
    target_shift_id: UUID
    already_linked: bool


class SessionPosHandoff(BaseModel):
    """Explicit destination for a normal cross-terminal POS handoff."""

    target_shift_id: UUID


class SessionPosHandoffRead(BaseModel):
    order_id: UUID
    amount_minor: int
    source_shift_id: UUID
    source_terminal_id: UUID
    target_shift_id: UUID
    target_terminal_id: UUID
    already_linked: bool


class PosTargetShiftRead(BaseModel):
    shift_id: UUID
    terminal_id: UUID
    terminal_name: str
    opened_by: UUID
    opened_by_name: str
    opened_at: datetime


class BookingCreate(BaseModel):
    station_id: UUID
    starts_at: datetime
    ends_at: datetime
    guest_name: str = Field(min_length=1, max_length=200)
    contact: str | None = Field(default=None, max_length=50)
    party_size: int = Field(default=1, gt=0)
    deposit_minor: int = Field(default=0, ge=0)


class BookingRead(BaseModel):
    id: UUID
    station_id: UUID
    station_code: str
    starts_at: datetime
    ends_at: datetime
    guest_name: str
    contact: str | None
    party_size: int
    deposit_minor: int
    status: str
    created_at: datetime


class BookingStatusUpdate(BaseModel):
    # "held" is the creation-only state — not a valid PATCH target, so it's
    # deliberately excluded here (see _BOOKING_TRANSITIONS below).
    status: Literal["consumed", "no_show", "cancelled"]


# A booking only ever transitions once, out of "held" — every other status
# is terminal. Keyed by *current* status so an invalid transition (e.g.
# cancelling an already-consumed/no-show/cancelled booking) is rejected
# instead of silently overwriting a settled outcome.
_BOOKING_TRANSITIONS: dict[str, set[str]] = {
    "held": {"consumed", "no_show", "cancelled"},
}


def _require_complete_package_billing_snapshot(
    gs: GamingSession,
    *,
    operation: str,
) -> None:
    if not has_complete_package_snapshot(gs):
        raise GamingBillingRepairRequiredError(
            "This package session's locked pricing snapshot is incomplete. Nothing was "
            f"{operation}. A protected owner must review the session before staff continue."
        )


def _billing_revision(gs: GamingSession) -> int:
    return int(getattr(gs, "billing_revision", 0) or 0)


def _effective_package_value(gs: GamingSession, field: str):
    if _billing_revision(gs) > 0:
        return getattr(gs, f"effective_{field}", None)
    return getattr(gs, field, None)


def _effective_base_price_minor(gs: GamingSession) -> int:
    return int(_effective_package_value(gs, "package_price_minor_snapshot") or 0)


def _effective_base_duration_minutes(gs: GamingSession) -> int:
    return int(_effective_package_value(gs, "package_duration_minutes_snapshot") or 0)


def _session_void_elapsed_ms(
    gs: GamingSession,
    *,
    server_now: datetime | None = None,
) -> int | None:
    """Return the server-authoritative play meter for Void and transfer evidence.

    A pre-0068 paused row without ``paused_at`` has no trustworthy frozen play
    boundary.  It remains voidable with a reason, but callers must not infer a
    duration from wall-clock time.  Ended rows are measured at their immutable
    end; live rows are measured at the supplied/current server instant.
    """
    if gs.status == "paused" and getattr(gs, "paused_at", None) is None:
        return None
    start_at = getattr(gs, "start_at", None)
    if gs.status in {"ended", "cancelled"}:
        at = getattr(gs, "end_at", None)
    elif gs.status == "paused":
        at = getattr(gs, "paused_at", None)
    else:
        at = server_now
    if at is None and gs.status not in {"ended", "cancelled"}:
        at = datetime.now(timezone.utc)
    if (
        at is None
        or start_at is None
        or at.tzinfo is None
        or start_at.tzinfo is None
        or at < start_at
    ):
        return None
    total_elapsed_ms = duration_ms(at - start_at)
    if completed_pause_ms(gs) > total_elapsed_ms:
        # A corrupt legacy row must never turn an unknown played duration into
        # a trustworthy zero through play_elapsed_ms()'s defensive clamp.
        return None
    return play_elapsed_ms(gs, at)


def _void_reason_policy(
    payload: SessionCancel,
    *,
    elapsed_ms: int | None,
) -> tuple[str, bool]:
    user_reason = payload.reason
    required = elapsed_ms is None or elapsed_ms >= _VOID_REASON_REQUIRED_AFTER_MS
    if user_reason is None and required:
        if elapsed_ms is None:
            detail = "The exact played time is unavailable"
        else:
            detail = "This session has reached 30 minutes of played time"
        raise BusinessRuleError(
            f"{detail}. Enter a reason before voiding it.",
            details={
                "issue": "gaming_void_reason_required",
                "server_play_elapsed_ms": elapsed_ms,
                "reason_required_after_ms": _VOID_REASON_REQUIRED_AFTER_MS,
            },
        )
    return user_reason or _VOID_WITHOUT_USER_REASON, user_reason is not None


def session_read(gs: GamingSession) -> SessionRead:
    timer_ends_at = timer_deadline(gs)
    void_elapsed_ms = _session_void_elapsed_ms(gs)
    return SessionRead(
        id=gs.id,
        station_id=gs.station_id,
        shift_id=gs.shift_id,
        status=gs.status,
        start_at=gs.start_at,
        end_at=gs.end_at,
        timer_minutes=gs.timer_minutes,
        timer_ends_at=timer_ends_at,
        paused_minutes=int(getattr(gs, "paused_minutes", 0) or 0),
        paused_at=getattr(gs, "paused_at", None),
        paused_duration_ms=completed_pause_ms(gs),
        pause_version=int(getattr(gs, "pause_version", 0) or 0),
        last_pause_transition_at=getattr(gs, "last_pause_transition_at", None),
        timer_alarm_version=int(getattr(gs, "pause_version", 0) or 0),
        pause_available=get_settings().gaming_pause_enabled,
        billable_minutes=gs.billable_minutes,
        amount_minor=gs.amount_minor,
        customer_name=gs.customer_name,
        customer_phone=gs.customer_phone,
        customer_id=gs.customer_id,
        rate_per_hour_minor=gs.rate_per_hour_minor,
        order_id=gs.order_id,
        retained_addon_order_id=getattr(gs, "retained_addon_order_id", None),
        cancel_reason=gs.cancel_reason,
        cancelled_at=getattr(gs, "cancelled_at", None),
        cancelled_by=getattr(gs, "cancelled_by", None),
        server_play_elapsed_ms=void_elapsed_ms,
        void_reason_required=(
            void_elapsed_ms is None
            or void_elapsed_ms >= _VOID_REASON_REQUIRED_AFTER_MS
        ),
        billing_mode=resolved_billing_mode(gs),
        package_id=gs.package_id,
        package_price_minor_snapshot=getattr(gs, "package_price_minor_snapshot", None),
        package_duration_minutes_snapshot=getattr(gs, "package_duration_minutes_snapshot", None),
        package_variant_snapshot=getattr(gs, "package_variant_snapshot", None),
        package_station_type_snapshot=getattr(gs, "package_station_type_snapshot", None),
        package_pricing_tier_snapshot=getattr(gs, "package_pricing_tier_snapshot", None),
        extra_controllers=int(gs.extra_controllers or 0),
        participant_revision=int(getattr(gs, "participant_revision", 0) or 0),
        billing_revision=_billing_revision(gs),
        effective_package_id=_effective_package_value(gs, "package_id"),
        effective_package_price_minor=_effective_package_value(
            gs, "package_price_minor_snapshot"
        ),
        effective_package_duration_minutes=_effective_package_value(
            gs, "package_duration_minutes_snapshot"
        ),
        effective_package_variant=_effective_package_value(
            gs, "package_variant_snapshot"
        ),
        effective_package_station_type=_effective_package_value(
            gs, "package_station_type_snapshot"
        ),
        effective_package_pricing_tier=_effective_package_value(
            gs, "package_pricing_tier_snapshot"
        ),
    )


def session_addon_read(addon: GamingSessionAddon) -> SessionAddonRead:
    return SessionAddonRead(
        id=addon.id,
        gaming_session_id=addon.gaming_session_id,
        client_line_id=addon.client_line_id,
        menu_item_id=addon.menu_item_id,
        menu_item_name=addon.menu_item_name_snapshot,
        menu_item_type=addon.menu_item_type_snapshot,
        variant_id=addon.variant_id,
        variant_snapshot=addon.variant_snapshot,
        modifiers=list(addon.modifiers or []),
        qty=int(addon.qty),
        catalog_unit_price_minor=int(addon.catalog_unit_price_minor),
        unit_price_minor=int(addon.unit_price_minor),
        line_total_minor=int(addon.line_total_minor),
        discount_minor=int(addon.discount_minor),
        hsn_or_sac=addon.hsn_or_sac,
        tax_rate=float(addon.tax_rate),
        taxable_value_minor=int(addon.taxable_value_minor),
        cgst_minor=int(addon.cgst_minor),
        sgst_minor=int(addon.sgst_minor),
        igst_minor=int(addon.igst_minor),
        cess_minor=int(addon.cess_minor),
        note=addon.note,
        created_by=addon.created_by,
        created_terminal_id=addon.created_terminal_id,
        created_at=addon.created_at,
        voided_at=addon.voided_at,
        voided_by=addon.voided_by,
        void_reason=addon.void_reason,
    )


def _extension_not_applied(
    gaming_session: GamingSession,
    *,
    reason_code: str,
    message: str,
) -> GamingExtensionNotAppliedError:
    """Build the sole discard-safe extension rejection.

    Callers may use this only after proving the durable ledger has no matching
    key and the session's company/branch/terminal scope is exact.
    """
    return GamingExtensionNotAppliedError(
        f"{message} This saved extension has no charge receipt and was not applied.",
        details={
            "session_id": str(gaming_session.id),
            "session_status": gaming_session.status,
            "reason_code": reason_code,
        },
    )


def session_amount_minor(billable_minutes: int, rate_per_hour_minor: int) -> int:
    """Ceiling-bill whole minutes using integer minor-unit arithmetic."""
    if billable_minutes <= 0 or rate_per_hour_minor <= 0:
        return 0
    return (billable_minutes * rate_per_hour_minor + 59) // 60


# ₹30 per extra controller per hour, ₹30 minimum per controller — printed
# pricing card, "applicable for more than 2 players".
EXTRA_CONTROLLER_PRICE_PER_HOUR_MINOR = 3000
EXTRA_CONTROLLER_MIN_CHARGE_MINOR = 3000


def extra_controller_surcharge_minor(*, extra_controllers: int, duration_minutes: int) -> int:
    """One extra-controller charge per player beyond the base package mode.

    Priced per hour of the package's own duration (not actual elapsed play
    time — package sessions are prepaid, fixed-price slots), with a ₹30
    floor per controller so even a 15-minute slot costs a full ₹30 to add
    a controller to.
    """
    if extra_controllers <= 0 or duration_minutes <= 0:
        return 0
    hours = ceil(duration_minutes / 60)
    per_controller = max(
        EXTRA_CONTROLLER_MIN_CHARGE_MINOR, hours * EXTRA_CONTROLLER_PRICE_PER_HOUR_MINOR
    )
    return extra_controllers * per_controller


def extra_controller_surcharge_delta_minor(
    *,
    extra_controllers: int,
    duration_before_minutes: int,
    duration_after_minutes: int,
) -> int:
    """Return only the incremental controller charge at a timer boundary.

    The printed rule is ₹30 per controller per started hour with a ₹30 minimum
    across the purchased session. Charging each extension independently would
    apply that minimum repeatedly (30m + 30m incorrectly becoming ₹60).
    """
    if duration_before_minutes < 0 or duration_after_minutes < duration_before_minutes:
        raise ValueError("controller surcharge duration must be monotonic and non-negative")
    before = extra_controller_surcharge_minor(
        extra_controllers=extra_controllers,
        duration_minutes=duration_before_minutes,
    )
    after = extra_controller_surcharge_minor(
        extra_controllers=extra_controllers,
        duration_minutes=duration_after_minutes,
    )
    return after - before


def resolve_package_extra_controllers(
    *,
    station_type: str,
    variant: str,
    included_players: int,
    max_players: int,
    extra_controllers: int,
    player_count: int | None,
) -> int:
    """Validate player capacity and normalize Code 21/22 request shapes."""
    if not 1 <= included_players <= max_players <= 10:
        raise BusinessRuleError(
            "The selected package has invalid player limits. Ask an owner to review it."
        )

    resolved_extra = extra_controllers
    if player_count is not None:
        if player_count < included_players:
            raise BusinessRuleError(
                f"This package includes {included_players} player(s); "
                "the selected player count is too low."
            )
        derived_extra = player_count - included_players
        if extra_controllers not in {0, derived_extra}:
            raise BusinessRuleError(
                "player_count and extra_controllers describe different party sizes"
            )
        resolved_extra = derived_extra

    total_players = included_players + resolved_extra
    if total_players > max_players:
        raise BusinessRuleError(
            f"This package supports at most {max_players} player(s)."
        )

    supports_extra_controllers = (
        station_type == "ps5"
        and variant == "dual"
        and included_players == 2
        and max_players > included_players
    )
    if resolved_extra > 0 and not supports_extra_controllers:
        raise BusinessRuleError(
            "Additional controllers are only available with an eligible Dual Mode PS5 package."
        )
    return resolved_extra


def _current_gaming_branch_id(tenant: TenantContext) -> UUID:
    if tenant.branch_id is None:
        raise BusinessRuleError("select a branch or terminal before managing gaming stations")
    return tenant.branch_id


async def _require_terminal_purpose(
    session,
    *,
    tenant: TenantContext,
    allowed: frozenset[str],
    invalid_message: str,
) -> Terminal:
    """Resolve the selected terminal and enforce its operational capability.

    Terminal names are editable display labels and therefore must never drive
    financial routing. Purpose is the durable, database-constrained contract.
    """
    if tenant.terminal_id is None or tenant.branch_id is None:
        raise BusinessRuleError(
            "Select a terminal in this shop before managing gaming sessions."
        )
    terminal = await session.get(Terminal, tenant.terminal_id)
    if terminal is None or terminal.branch_id != tenant.branch_id:
        raise BusinessRuleError(
            "The selected terminal is not valid for this shop. Refresh your terminal selection."
        )
    if getattr(terminal, "is_active", True) is False:
        raise BusinessRuleError(
            "The selected workspace is archived. Reload the app and use the active "
            "Hybrid workspace."
        )
    if terminal.purpose not in allowed:
        raise BusinessRuleError(invalid_message)
    return terminal


def _require_idempotency(request: Request) -> tuple[str, str]:
    key = getattr(request.state, "idempotency_key", None)
    request_hash = getattr(request.state, "idempotency_request_hash", None)
    if not key or not request_hash:
        raise BusinessRuleError("Idempotency-Key header required for gaming session writes")
    return str(key), str(request_hash)


def _is_legacy_ios_online_request(request: Request) -> bool:
    """Recognize the shipped pre-version-header iOS client narrowly.

    The current release scope is Android, but deploying the hardened backend
    must not turn the already-distributed iOS Gaming flow into an unexplained
    422. This path does not trust client time or cached pricing: it is online
    only, uses the current locked station rate, and relies on station/session
    row locks for natural duplicate safety.
    """
    headers = getattr(request, "headers", {})
    user_agent = str(headers.get("user-agent", "")).strip()
    return (
        user_agent.startswith("DCompanyERP-iOSNative/")
        and not str(headers.get("X-Client-Platform", "")).strip()
        and not str(headers.get("X-Offline-Captured", "")).strip()
    )


def _gaming_idempotency_or_legacy_ios(
    request: Request,
) -> tuple[str | None, str | None]:
    key = getattr(request.state, "idempotency_key", None)
    request_hash = getattr(request.state, "idempotency_request_hash", None)
    if key and request_hash:
        return str(key), str(request_hash)
    if _is_legacy_ios_online_request(request):
        return None, None
    return _require_idempotency(request)


def _require_package_snapshot(
    package: GamingPackage,
    *,
    expected_price_minor: int,
    expected_duration_minutes: int,
    expected_variant: str,
) -> None:
    """Reject a cached package selection instead of silently repricing it."""
    if (
        int(package.price_minor) != expected_price_minor
        or int(package.duration_minutes) != expected_duration_minutes
        or package.variant != expected_variant
    ):
        raise ConflictError(
            "Package pricing changed after it was selected. Refresh Gaming and "
            "select the package again."
        )


def _elapsed_billable_whole_minutes(
    *,
    started_at: datetime,
    server_now: datetime,
    paused_minutes: int,
) -> int:
    elapsed_seconds = max(0.0, (server_now - started_at).total_seconds())
    elapsed_minutes = ceil(elapsed_seconds / 60) if elapsed_seconds > 0 else 0
    return max(0, elapsed_minutes - max(0, int(paused_minutes or 0)))


def _require_repaired_ended_amount(gs: GamingSession) -> int:
    """Fail closed when a historical ended row has no authoritative bill."""
    if gs.amount_minor is None:
        raise GamingBillingRepairRequiredError(
            "This stopped session is missing its billed amount. Nothing was changed. "
            "A protected owner must review the session and use Repair billing before "
            "it can be sent to POS or cancelled."
        )
    return int(gs.amount_minor)


async def _require_session_pos_eligible(
    session,
    *,
    gaming_session: GamingSession,
) -> None:
    """Require either a charge for play or an active staged POS line.

    Complimentary play is valid, and a staged item may itself legitimately
    round the final order to zero. Such an item must still reach POS so its
    stock movement, receipt, and audit lifecycle can complete through the
    existing zero-total finalization path. Only a zero-value session with no
    active item belongs on the reasoned session-cancellation path.
    """
    gaming_amount_minor = _require_repaired_ended_amount(gaming_session)
    await _assert_participant_settlement_consistent(session, gaming_session)
    await _assert_package_amendment_consistent(session, gaming_session)
    # The overwhelmingly common paid-session path needs no add-on lookup.
    # Besides avoiding an unnecessary query on every handoff, this preserves
    # compatibility with callers/tests whose lightweight session adapter only
    # implements the reads required for an ordinary positive play charge.
    if gaming_amount_minor > 0:
        return
    active_addon_count = int(
        (
            await session.execute(
                select(func.count(GamingSessionAddon.id)).where(
                    GamingSessionAddon.company_id == gaming_session.company_id,
                    GamingSessionAddon.gaming_session_id == gaming_session.id,
                    GamingSessionAddon.voided_at.is_(None),
                )
            )
        ).scalar_one()
        or 0
    )
    if active_addon_count == 0:
        raise BusinessRuleError(
            "The session has no play charge or saved items. Cancel it with a reason instead."
        )


def _validated_offline_action_time(
    *,
    request: Request,
    captured_at: datetime,
    server_now: datetime,
    action_label: str,
    minimum_at: datetime | None = None,
) -> datetime:
    """Validate one client-captured timestamp used by a durable outbox write.

    Caller-supplied session times change a financial result. Accept them only
    when offline provenance headers agree with the body and are bound to the
    exact idempotent action. Ordinary callers remain on server receipt time.
    """
    action_title = action_label.capitalize()
    if captured_at.tzinfo is None:
        raise BusinessRuleError(f"{action_title} time must include a timezone.")

    offline_header = request.headers.get("X-Offline-Captured", "").strip().lower()
    if offline_header not in {"1", "true", "yes"}:
        raise BusinessRuleError(
            f"A captured {action_label} time is accepted only for an offline saved action."
        )

    idempotency_key = str(getattr(request.state, "idempotency_key", "") or "")
    client_action_id = request.headers.get("X-Client-Action-Id", "").strip()
    if not client_action_id:
        raise BusinessRuleError(
            f"Offline {action_label} is missing its durable action identity."
        )
    if client_action_id != idempotency_key:
        raise BusinessRuleError(
            f"Offline {action_label} action identity does not match its idempotency key. "
            "Nothing was changed."
        )

    provenance_raw = request.headers.get("X-Client-Occurred-At")
    if not provenance_raw:
        raise BusinessRuleError(
            f"Offline {action_label} is missing captured-time provenance."
        )
    try:
        provenance = datetime.fromisoformat(
            provenance_raw.strip().replace("Z", "+00:00")
        )
    except (TypeError, ValueError) as exc:
        raise BusinessRuleError(
            f"Offline {action_label} has invalid captured-time provenance."
        ) from exc
    if provenance.tzinfo is None:
        raise BusinessRuleError(
            f"Offline {action_label} provenance must include a timezone."
        )

    captured = captured_at.astimezone(timezone.utc)
    provenance = provenance.astimezone(timezone.utc)
    now = server_now.astimezone(timezone.utc)
    if abs((provenance - captured).total_seconds()) > 1:
        raise BusinessRuleError(
            f"Saved {action_label} time does not match its audit provenance. "
            "Nothing was changed."
        )
    if minimum_at is not None and captured < minimum_at.astimezone(timezone.utc):
        raise BusinessRuleError(
            f"{action_title} time cannot be before the session started."
        )
    if captured > now + timedelta(minutes=5):
        raise BusinessRuleError(
            f"{action_title} time is in the future. Correct the tablet clock and try again."
        )
    return captured


def _validated_offline_session_end(
    *,
    request: Request,
    ended_at: datetime,
    started_at: datetime,
    server_now: datetime,
) -> datetime:
    return _validated_offline_action_time(
        request=request,
        captured_at=ended_at,
        server_now=server_now,
        action_label="session stop",
        minimum_at=started_at,
    )


def _validated_legacy_outbox_times(
    *,
    captured_started_at: datetime,
    captured_stopped_at: datetime | None,
    server_now: datetime,
) -> tuple[datetime, datetime | None]:
    if captured_started_at.tzinfo is None:
        raise BusinessRuleError("Captured session start time must include a timezone.")
    if captured_stopped_at is not None and captured_stopped_at.tzinfo is None:
        raise BusinessRuleError("Captured session stop time must include a timezone.")

    started = captured_started_at.astimezone(timezone.utc)
    stopped = (
        captured_stopped_at.astimezone(timezone.utc)
        if captured_stopped_at is not None
        else None
    )
    now = server_now.astimezone(timezone.utc)
    if started > now + timedelta(minutes=5):
        raise BusinessRuleError(
            "Captured session start time is in the future. Correct the tablet clock first."
        )
    if stopped is not None:
        if stopped < started:
            raise BusinessRuleError(
                "Captured session stop time cannot be before its captured start time."
            )
        if stopped > now + timedelta(minutes=5):
            raise BusinessRuleError(
                "Captured session stop time is in the future. Correct the tablet clock first."
            )
    return started, stopped


def _legacy_resolution_request_snapshot(
    *,
    payload: LegacyOutboxResolution,
    captured_started_at: datetime,
    captured_stopped_at: datetime | None,
    tenant: TenantContext,
) -> dict[str, str | None]:
    """Canonical immutable owner decision recorded outside the prunable key store."""
    return {
        "company_id": str(tenant.company_id),
        "branch_id": str(tenant.branch_id),
        "terminal_id": str(tenant.terminal_id),
        "local_action_id": str(payload.local_action_id),
        "station_id": str(payload.station_id),
        "shift_id": str(payload.shift_id) if payload.shift_id is not None else None,
        "captured_started_at": captured_started_at.isoformat(),
        "captured_stopped_at": (
            captured_stopped_at.isoformat()
            if captured_stopped_at is not None
            else None
        ),
        "package_id": str(payload.package_id) if payload.package_id is not None else None,
        "expected_rate_per_hour_minor": (
            str(payload.expected_rate_per_hour_minor)
            if payload.expected_rate_per_hour_minor is not None
            else None
        ),
        "resolution": payload.resolution,
        "reference_order_id": (
            str(payload.reference_order_id)
            if payload.reference_order_id is not None
            else None
        ),
        "reason": payload.reason,
    }


async def _durable_legacy_resolution_receipt(
    session,
    *,
    payload: LegacyOutboxResolution,
    request_hash: str,
    request_snapshot: dict[str, str | None],
    tenant: TenantContext,
) -> LegacyOutboxResolutionRead | None:
    """Replay the append-only receipt after its ordinary idempotency row expires.

    The audit receipt is intentionally checked before reserving a new key. One
    local action can therefore never acquire a second owner decision or paid
    order merely because retention cleanup removed ``idempotency_keys``.
    """
    rows = (
        (
            await session.execute(
                select(AuditLog)
                .where(
                    AuditLog.company_id == tenant.company_id,
                    AuditLog.action == "gaming_legacy_outbox_resolution",
                    AuditLog.entity_type == "GamingLegacyOutbox",
                    AuditLog.entity_id == str(payload.local_action_id),
                )
                .order_by(AuditLog.id)
            )
        )
        .scalars()
        .all()
    )
    if not rows:
        return None
    if len(rows) != 1:
        raise ConflictError(
            "More than one protected-owner receipt exists for this saved gaming "
            "action. Nothing was changed; contact support for audit review."
        )

    audit = rows[0]
    after = audit.after if isinstance(audit.after, dict) else {}
    stored_request = after.get("resolution_request")
    stored_receipt = after.get("resolution_receipt")
    if audit.actor_user_id != tenant.user_id:
        raise ConflictError(
            "This saved gaming action was resolved by a different protected owner. "
            "The original receipt was preserved unchanged."
        )
    if (
        after.get("resolution_idempotency_key")
        != f"gaming-legacy-outbox-resolution:{payload.local_action_id}"
        or after.get("resolution_request_hash") != request_hash
        or stored_request != request_snapshot
    ):
        raise ConflictError(
            "This saved gaming action already has a different protected-owner "
            "resolution receipt. The original decision was preserved unchanged."
        )
    if not isinstance(stored_receipt, dict):
        raise ConflictError(
            "This saved gaming action has an incomplete protected-owner receipt. "
            "Nothing was changed; contact support for audit review."
        )
    try:
        return LegacyOutboxResolutionRead.model_validate(
            {
                **stored_receipt,
                "receipt_id": audit.id,
                "resolved_at": audit.created_at,
            }
        )
    except ValidationError as exc:
        raise ConflictError(
            "This saved gaming action has an invalid protected-owner receipt. "
            "Nothing was changed; contact support for audit review."
        ) from exc


def _same_utc_instant(left: datetime, right: datetime) -> bool:
    """Compare two already-validated financial timestamps without tolerance."""
    return left.astimezone(timezone.utc) == right.astimezone(timezone.utc)


def _gaming_start_action_id(idempotency_key: str) -> UUID | None:
    prefix = "gaming-session-start:"
    if not idempotency_key.startswith(prefix):
        return None
    try:
        action_id = UUID(idempotency_key.removeprefix(prefix))
    except ValueError:
        return None
    return action_id if idempotency_key == f"{prefix}{action_id}" else None


async def _durable_rejected_gaming_start_response(
    session: SessionDep,
    *,
    idempotency_key: str,
    request_hash: str,
    tenant: TenantContext,
) -> JSONResponse | None:
    """Replay one exact rejected offline Start after ordinary key cleanup."""
    local_action_id = _gaming_start_action_id(idempotency_key)
    if local_action_id is None:
        return None
    rows = (
        (
            await session.execute(
                select(AuditLog)
                .where(
                    AuditLog.company_id == tenant.company_id,
                    AuditLog.action == "gaming_session_start_rejected",
                    AuditLog.entity_type == "GamingSessionStart",
                    AuditLog.entity_id == str(local_action_id),
                )
                .order_by(AuditLog.id)
            )
        )
        .scalars()
        .all()
    )
    if not rows:
        return None
    if len(rows) != 1:
        raise ConflictError(
            "More than one rejected Start receipt exists for this saved action. "
            "Nothing was changed; contact support for audit review."
        )
    receipt = rows[0]
    after = receipt.after if isinstance(receipt.after, dict) else {}
    if (
        receipt.actor_user_id != tenant.user_id
        or receipt.terminal_id != tenant.terminal_id
        or after.get("idempotency_key") != idempotency_key
        or after.get("request_hash") != request_hash
    ):
        raise IdempotencyConflict(
            "Idempotency-Key reused by a different request, user, or terminal",
            details={"key": idempotency_key},
        )
    response_status = after.get("response_status")
    response_body = after.get("response_body")
    if response_status != BusinessRuleError.status_code or not isinstance(
        response_body, dict
    ):
        raise ConflictError(
            "The rejected Start receipt is incomplete. Nothing was changed; "
            "contact support for audit review."
        )
    return JSONResponse(status_code=response_status, content=response_body)


async def _shift_history_has_only_distinct_start_actions(
    session: SessionDep,
    *,
    shift: Shift,
    idempotency_key: str,
    tenant: TenantContext,
) -> bool:
    """Prove every surviving Start in the shift belongs to another action."""
    sessions = (
        (
            await session.execute(
                select(GamingSession).where(
                    GamingSession.company_id == tenant.company_id,
                    GamingSession.shift_id == shift.id,
                )
            )
        )
        .scalars()
        .all()
    )
    audits = (
        (
            await session.execute(
                select(AuditLog)
                .where(
                    AuditLog.company_id == tenant.company_id,
                    AuditLog.action == "create",
                    AuditLog.entity_type == "GamingSession",
                    or_(
                        AuditLog.client_action_id == idempotency_key,
                        AuditLog.after.contains({"shift_id": str(shift.id)}),
                    ),
                )
                .order_by(AuditLog.id)
            )
        )
        .scalars()
        .all()
    )
    if any(audit.client_action_id == idempotency_key for audit in audits):
        return False

    audits_by_session: dict[str, list[AuditLog]] = {}
    for audit in audits:
        audits_by_session.setdefault(audit.entity_id, []).append(audit)
    sessions_by_id = {str(gaming_session.id): gaming_session for gaming_session in sessions}

    # An orphan create audit may be the only surviving evidence of the
    # accepted action after cleanup. Never classify it as unrelated.
    if set(audits_by_session) != set(sessions_by_id):
        return False

    distinct_action_keys: set[str] = set()
    for session_id, gaming_session in sessions_by_id.items():
        matching_audits = audits_by_session.get(session_id, [])
        if len(matching_audits) != 1:
            return False
        audit = matching_audits[0]
        action_key = audit.client_action_id or ""
        after = audit.after if isinstance(audit.after, dict) else {}
        try:
            audited_started_at = datetime.fromisoformat(
                str(after["start_at"]).replace("Z", "+00:00")
            )
        except (KeyError, TypeError, ValueError):
            return False
        if (
            _gaming_start_action_id(action_key) is None
            or action_key == idempotency_key
            or action_key in distinct_action_keys
            or audit.actor_user_id is None
            or audit.terminal_id != shift.terminal_id
            or not audit.request_id
            or audit.client_platform not in {"android", "web"}
            or (
                audit.client_platform == "android"
                and (
                    audit.client_version_code is None
                    or audit.client_version_code
                    < _REJECTED_START_RECEIPT_MIN_ANDROID_VERSION_CODE
                )
            )
            or str(after.get("id")) != session_id
            or str(after.get("company_id")) != str(tenant.company_id)
            or str(after.get("shift_id")) != str(shift.id)
            or audited_started_at.tzinfo is None
            or not _same_utc_instant(audited_started_at, gaming_session.start_at)
        ):
            return False
        accepted_key = await session.get(IdempotencyKey, action_key)
        accepted_body = (
            accepted_key.response_body
            if accepted_key is not None
            and isinstance(accepted_key.response_body, dict)
            else {}
        )
        try:
            accepted_started_at = datetime.fromisoformat(
                str(accepted_body["start_at"]).replace("Z", "+00:00")
            )
        except (KeyError, TypeError, ValueError):
            return False
        if (
            accepted_key is None
            or accepted_key.response_status != status.HTTP_201_CREATED
            or accepted_key.user_id != audit.actor_user_id
            or accepted_key.terminal_id != shift.terminal_id
            or len(accepted_key.request_hash) != 64
            or any(
                char not in "0123456789abcdef"
                for char in accepted_key.request_hash.lower()
            )
            or str(accepted_body.get("id")) != session_id
            or str(accepted_body.get("shift_id")) != str(shift.id)
            or str(accepted_body.get("station_id"))
            != str(after.get("station_id"))
            or accepted_started_at.tzinfo is None
            or not _same_utc_instant(
                accepted_started_at, gaming_session.start_at
            )
        ):
            return False
        distinct_action_keys.add(action_key)
    return True


async def _record_inactive_station_start_rejection(
    session: SessionDep,
    *,
    payload: SessionStart,
    started_at: datetime,
    station: Station,
    request: Request,
    idempotency_key: str,
    request_hash: str,
    tenant: TenantContext,
) -> JSONResponse | None:
    """Persist proof that one exact Android offline Start created no session."""
    local_action_id = _gaming_start_action_id(idempotency_key)
    client_version_code = parse_client_version_code(
        request.headers.get("X-Client-Version-Code")
    )
    if (
        local_action_id is None
        or tenant.terminal_id is None
        or request.headers.get("X-Client-Platform", "").strip().lower() != "android"
        or client_version_code is None
        or client_version_code < _REJECTED_START_RECEIPT_MIN_ANDROID_VERSION_CODE
        or request.headers.get("X-Offline-Captured", "").strip().lower()
        not in {"1", "true", "yes"}
        or request.headers.get("X-Client-Action-Id", "").strip()
        != idempotency_key
        or payload.started_at is None
    ):
        return None
    terminal = await session.get(Terminal, tenant.terminal_id)
    captured_shift = (
        await session.execute(
            select(Shift)
            .where(
                Shift.id == payload.shift_id,
                Shift.company_id == tenant.company_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if (
        terminal is None
        or terminal.branch_id != tenant.branch_id
        or not terminal.is_active
        or terminal.purpose not in _GAMING_SOURCE_TERMINAL_PURPOSES
        or captured_shift is None
        or captured_shift.company_id != tenant.company_id
        or captured_shift.branch_id != tenant.branch_id
        or captured_shift.branch_id != station.branch_id
        or captured_shift.terminal_id != tenant.terminal_id
        or started_at
        < captured_shift.opened_at.astimezone(timezone.utc) - timedelta(seconds=1)
        or (
            captured_shift.closed_at is not None
            and started_at > captured_shift.closed_at.astimezone(timezone.utc)
        )
    ):
        # Preserve the ordinary inactive-station response, but do not turn an
        # unverified shift scope into durable recovery authority.
        return None
    # Caller-controlled timestamps and provenance headers cannot prove an
    # earlier same-shift session is unrelated. Require every surviving session
    # to have one create audit plus its still-live successful idempotency
    # receipt, both bound to a different canonical Start action. Missing,
    # duplicate, malformed, same-action, and orphan evidence all fail closed.
    if not await _shift_history_has_only_distinct_start_actions(
        session,
        shift=captured_shift,
        idempotency_key=idempotency_key,
        tenant=tenant,
    ):
        return None
    error_body = {
        "error": {
            "code": "business_rule",
            "message": "station is not active",
            "details": {},
        }
    }
    session.add(
        AuditLog(
            actor_user_id=tenant.user_id,
            company_id=tenant.company_id,
            action="gaming_session_start_rejected",
            entity_type="GamingSessionStart",
            entity_id=str(local_action_id),
            before=None,
            after={
                "idempotency_key": idempotency_key,
                "request_hash": request_hash,
                "station_id": str(station.id),
                "shift_id": str(payload.shift_id),
                "branch_id": str(tenant.branch_id),
                "terminal_id": str(tenant.terminal_id),
                "captured_started_at": started_at.isoformat(),
                "package_id": (
                    str(payload.package_id) if payload.package_id is not None else None
                ),
                "expected_rate_per_hour_minor": payload.expected_rate_per_hour_minor,
                "rejection_code": "station_inactive",
                "response_status": BusinessRuleError.status_code,
                "response_body": error_body,
            },
            terminal_id=tenant.terminal_id,
            reason="station_inactive",
        )
    )
    await session.flush()
    await store_response(
        session,
        key=idempotency_key,
        status_code=BusinessRuleError.status_code,
        body=error_body,
    )
    return JSONResponse(
        status_code=BusinessRuleError.status_code,
        content=error_body,
    )


async def _legacy_resolution_shift(
    session,
    *,
    shift_id: UUID,
    station: Station,
    captured_started_at: datetime,
    tenant: TenantContext,
) -> Shift:
    shift = (
        await session.execute(
            select(Shift).where(Shift.id == shift_id)
        )
    ).scalar_one_or_none()
    if shift is None or shift.company_id != tenant.company_id:
        raise NotFoundError("captured shift not found")
    if (
        shift.branch_id != tenant.branch_id
        or shift.terminal_id != tenant.terminal_id
        or shift.branch_id != station.branch_id
    ):
        raise BusinessRuleError(
            "The captured shift does not belong to the selected branch, terminal, "
            "and gaming station. The saved action was kept unchanged."
        )
    if captured_started_at < shift.opened_at.astimezone(timezone.utc) - timedelta(
        seconds=1
    ):
        raise BusinessRuleError(
            "The captured gaming start predates its shift. The saved action was kept "
            "unchanged for owner review."
        )
    return shift


def _legacy_start_audit_matches_session(
    audit: AuditLog,
    *,
    gaming_session: GamingSession,
    shift: Shift,
    station: Station,
    captured_started_at: datetime,
    original_start_key: str,
    package_id: UUID | None,
    expected_rate_per_hour_minor: int | None,
) -> bool:
    after = audit.after if isinstance(audit.after, dict) else {}
    try:
        recorded_start = datetime.fromisoformat(
            str(after["start_at"]).replace("Z", "+00:00")
        )
    except (KeyError, TypeError, ValueError):
        return False
    if recorded_start.tzinfo is None:
        return False
    recorded_package_id = after.get("package_id")
    recorded_opened_by = after.get("opened_by")
    try:
        recorded_rate = int(after["rate_per_hour_minor"])
    except (KeyError, TypeError, ValueError):
        recorded_rate = None
    return all(
        (
            audit.action == "create",
            audit.entity_type == "GamingSession",
            audit.entity_id == str(gaming_session.id),
            audit.company_id == gaming_session.company_id,
            audit.client_action_id == original_start_key,
            audit.client_platform == "android",
            audit.client_was_offline is True,
            audit.client_reported_at is not None,
            _same_utc_instant(audit.client_reported_at, captured_started_at),
            audit.terminal_id == shift.terminal_id,
            str(after.get("company_id")) == str(gaming_session.company_id),
            str(after.get("station_id")) == str(station.id),
            str(after.get("shift_id")) == str(shift.id),
            recorded_opened_by is not None,
            (
                audit.actor_user_id is None
                or str(audit.actor_user_id) == str(recorded_opened_by)
            ),
            (
                gaming_session.opened_by is None
                or str(gaming_session.opened_by) == str(recorded_opened_by)
            ),
            _same_utc_instant(recorded_start, gaming_session.start_at),
            (
                recorded_package_id is None
                if package_id is None
                else str(recorded_package_id) == str(package_id)
            ),
            (
                expected_rate_per_hour_minor is None
                or (
                    recorded_rate is not None
                    and recorded_rate == expected_rate_per_hour_minor
                    and int(gaming_session.rate_per_hour_minor)
                    == expected_rate_per_hour_minor
                )
            ),
        )
    )


async def _legacy_stop_recovery_outcome(
    session,
    *,
    gaming_session: GamingSession,
    captured_stopped_at: datetime | None,
    original_local_action_id: UUID,
    shift: Shift,
) -> str:
    if captured_stopped_at is None:
        return "not_captured"
    if gaming_session.end_at is None:
        return "pending_against_active_session"
    if _same_utc_instant(captured_stopped_at, gaming_session.end_at):
        return "matches_authoritative_end"

    stop_key = f"gaming-session-stop:{original_local_action_id}"
    rows = (
        (
            await session.execute(
                select(AuditLog).where(
                    AuditLog.company_id == gaming_session.company_id,
                    AuditLog.entity_type == "GamingSession",
                    AuditLog.entity_id == str(gaming_session.id),
                    AuditLog.client_action_id == stop_key,
                    AuditLog.action == "update",
                )
            )
        )
        .scalars()
        .all()
    )
    if len(rows) != 1:
        return "superseded_by_authoritative_terminal_state"
    audit = rows[0]
    after = audit.after if isinstance(audit.after, dict) else {}
    try:
        recorded_end = datetime.fromisoformat(
            str(after["end_at"]).replace("Z", "+00:00")
        )
    except (KeyError, TypeError, ValueError):
        return "superseded_by_authoritative_terminal_state"
    matching_audit = bool(
        recorded_end.tzinfo is not None
        and audit.action == "update"
        and audit.client_platform == "android"
        and audit.client_was_offline is True
        and audit.client_reported_at is not None
        and _same_utc_instant(audit.client_reported_at, captured_stopped_at)
        and audit.terminal_id == shift.terminal_id
        and _same_utc_instant(recorded_end, gaming_session.end_at)
    )
    return (
        "matched_original_stop_audit"
        if matching_audit
        else "superseded_by_authoritative_terminal_state"
    )


async def _exact_rejected_legacy_start_receipt(
    session: SessionDep,
    *,
    payload: LegacyOutboxResolution,
    station: Station,
    shift: Shift | None,
    captured_started_at: datetime,
    tenant: TenantContext,
) -> AuditLog | None:
    """Prove that this action was rejected before any server session existed."""
    rows: list[AuditLog] = (
        (
            await session.execute(
                select(AuditLog)
                .where(
                    AuditLog.company_id == tenant.company_id,
                    AuditLog.action == "gaming_session_start_rejected",
                    AuditLog.entity_type == "GamingSessionStart",
                    AuditLog.entity_id == str(payload.local_action_id),
                )
                .order_by(AuditLog.id)
            )
        )
        .scalars()
        .all()
    )
    if not rows:
        return None
    if len(rows) != 1:
        raise ConflictError(
            "More than one rejected Start receipt exists for this saved action. "
            "Nothing was changed; contact support for audit review."
        )
    receipt = rows[0]
    after = receipt.after if isinstance(receipt.after, dict) else {}
    try:
        recorded_started_at = datetime.fromisoformat(
            str(after["captured_started_at"]).replace("Z", "+00:00")
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ConflictError(
            "The rejected Start receipt is incomplete. The saved action was kept "
            "unchanged for support review."
        ) from exc
    exact = all(
        (
            shift is not None,
            receipt.client_platform == "android",
            receipt.client_version_code is not None,
            int(receipt.client_version_code or 0)
            >= _REJECTED_START_RECEIPT_MIN_ANDROID_VERSION_CODE,
            receipt.client_was_offline is True,
            receipt.client_action_id
            == f"gaming-session-start:{payload.local_action_id}",
            receipt.terminal_id == tenant.terminal_id,
            after.get("idempotency_key")
            == f"gaming-session-start:{payload.local_action_id}",
            isinstance(after.get("request_hash"), str),
            len(str(after.get("request_hash"))) == 64,
            after.get("rejection_code") == "station_inactive",
            after.get("response_status") == BusinessRuleError.status_code,
            str(after.get("station_id")) == str(station.id),
            str(after.get("shift_id")) == str(shift.id) if shift is not None else False,
            str(after.get("branch_id")) == str(tenant.branch_id),
            str(after.get("terminal_id")) == str(tenant.terminal_id),
            recorded_started_at.tzinfo is not None,
            _same_utc_instant(recorded_started_at, captured_started_at),
            (
                after.get("package_id") is None
                if payload.package_id is None
                else str(after.get("package_id")) == str(payload.package_id)
            ),
            # Android Start retains the station's hourly display rate even
            # when a fixed-price package was selected. Package recovery
            # intentionally omits that irrelevant rate; the package ID and
            # exact rejected action receipt remain the authority here.
            (
                payload.package_id is not None
                or after.get("expected_rate_per_hour_minor")
                == payload.expected_rate_per_hour_minor
            ),
        )
    )
    if not exact:
        raise ConflictError(
            "The rejected Start receipt does not exactly match this saved action. "
            "Nothing was changed; contact support for audit review."
        )
    return receipt


async def _authoritative_legacy_server_session(
    session,
    *,
    payload: LegacyOutboxResolution,
    station: Station,
    shift: Shift | None,
    captured_started_at: datetime,
    captured_stopped_at: datetime | None,
    tenant: TenantContext,
) -> tuple[GamingSession | None, str | None, str, str | None, SessionRead | None]:
    """Resolve an accepted client start without guessing from wall-clock proximity.

    The original idempotency response is the primary receipt. If that response
    was aged out, the append-only create audit can still bind the durable
    action ID to exactly one server session. A timestamp-only candidate never
    becomes authority; it merely blocks a contradictory no-play/manual-bill
    attestation for owner investigation.
    """
    original_start_key = f"gaming-session-start:{payload.local_action_id}"
    accepted_start = (
        await session.execute(
            select(IdempotencyKey)
            .where(IdempotencyKey.key == original_start_key)
            .with_for_update()
        )
    ).scalar_one_or_none()
    action_audits = (
        (
            await session.execute(
                select(AuditLog)
                .where(
                    AuditLog.company_id == tenant.company_id,
                    AuditLog.action == "create",
                    AuditLog.entity_type == "GamingSession",
                    AuditLog.client_action_id == original_start_key,
                )
                .order_by(AuditLog.id)
            )
        )
        .scalars()
        .all()
    )

    rejected_start = await _exact_rejected_legacy_start_receipt(
        session,
        payload=payload,
        station=station,
        shift=shift,
        captured_started_at=captured_started_at,
        tenant=tenant,
    )
    rejected_after = (
        rejected_start.after
        if rejected_start is not None and isinstance(rejected_start.after, dict)
        else {}
    )
    rejected_idempotency_row = bool(
        rejected_start is not None
        and accepted_start is not None
        and accepted_start.terminal_id == rejected_start.terminal_id
        and accepted_start.user_id == rejected_start.actor_user_id
        and accepted_start.request_hash == rejected_after.get("request_hash")
        and accepted_start.response_status == rejected_after.get("response_status")
        and accepted_start.response_body == rejected_after.get("response_body")
    )
    if rejected_start is not None and (
        (accepted_start is not None and not rejected_idempotency_row) or action_audits
    ):
        raise ConflictError(
            "The same gaming Start has both accepted and rejected server evidence. "
            "Nothing was changed; contact support for audit review."
        )
    if rejected_start is not None:
        return None, "rejected_start_receipt", original_start_key, None, None

    if (accepted_start is not None or action_audits) and shift is None:
        raise ConflictError(
            "The server has evidence for this gaming start, but the saved request has "
            "no captured server shift. The action was kept unchanged; refresh the "
            "tablet's shift mapping before owner recovery."
        )

    proof_source: str | None = None
    stored_response: SessionRead | None = None
    gaming_session: GamingSession | None = None

    if accepted_start is not None:
        assert shift is not None
        if (
            accepted_start.terminal_id != shift.terminal_id
            or accepted_start.response_status != status.HTTP_201_CREATED
            or accepted_start.response_body is None
        ):
            raise ConflictError(
                "The original gaming start has partial or conflicting server evidence. "
                "The saved action was kept unchanged for support review."
            )
        try:
            stored_response = SessionRead.model_validate(accepted_start.response_body)
        except ValidationError as exc:
            raise ConflictError(
                "The original gaming start receipt is incomplete. The saved action was "
                "kept unchanged for support review."
            ) from exc
        gaming_session = (
            await session.execute(
                select(GamingSession)
                .where(GamingSession.id == stored_response.id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        ).scalar_one_or_none()
        if gaming_session is None:
            raise ConflictError(
                "The original start receipt exists but its server session is missing. "
                "The saved action was kept unchanged for support review."
            )
        proof_source = "idempotency_response"
    elif action_audits:
        assert shift is not None
        if len(action_audits) != 1:
            raise ConflictError(
                "More than one server audit row claims this gaming action. The saved "
                "action was kept unchanged for support review."
            )
        try:
            audited_session_id = UUID(action_audits[0].entity_id)
        except (TypeError, ValueError) as exc:
            raise ConflictError(
                "The original gaming audit receipt is incomplete. The saved action was "
                "kept unchanged for support review."
            ) from exc
        gaming_session = (
            await session.execute(
                select(GamingSession)
                .where(GamingSession.id == audited_session_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        ).scalar_one_or_none()
        if gaming_session is None:
            raise ConflictError(
                "The original gaming audit exists but its server session is missing. "
                "The saved action was kept unchanged for support review."
            )
        proof_source = "audit_action"
    else:
        # No unkeyed/time-only candidate is authoritative enough to attach.
        # It is still contradictory evidence: a protected owner must never
        # attest no-play (or link a second manual bill) merely because the
        # prunable key is gone and the immutable action key is corrupt.
        plausible_audit_ids: list[int] = []
        plausible_session_ids: list[UUID] = []
        if shift is not None:
            if payload.package_id is not None:
                plausible_audit_ids = (
                    await session.execute(
                        select(AuditLog.id).where(
                            AuditLog.company_id == tenant.company_id,
                            AuditLog.action == "create",
                            AuditLog.entity_type == "GamingSession",
                            AuditLog.terminal_id == shift.terminal_id,
                            AuditLog.after.contains(
                                {
                                    "shift_id": str(shift.id),
                                    "package_id": str(payload.package_id),
                                }
                            ),
                        )
                    )
                ).scalars().all()
                plausible_session_ids = (
                    await session.execute(
                        select(GamingSession.id).where(
                            GamingSession.company_id == tenant.company_id,
                            GamingSession.shift_id == shift.id,
                            or_(
                                GamingSession.package_id == payload.package_id,
                                (
                                    GamingSession.package_id.is_(None)
                                    & (
                                        (GamingSession.billing_mode == "package")
                                        | GamingSession.package_price_minor_snapshot.is_not(
                                            None
                                        )
                                        | GamingSession.package_duration_minutes_snapshot.is_not(
                                            None
                                        )
                                    )
                                ),
                            ),
                        )
                    )
                ).scalars().all()
            else:
                plausible_audit_ids = (
                    await session.execute(
                        select(AuditLog.id).where(
                            AuditLog.company_id == tenant.company_id,
                            AuditLog.action == "create",
                            AuditLog.entity_type == "GamingSession",
                            AuditLog.terminal_id == shift.terminal_id,
                            AuditLog.after.contains(
                                {
                                    "shift_id": str(shift.id),
                                    "station_id": str(station.id),
                                    "package_id": None,
                                }
                            ),
                        )
                    )
                ).scalars().all()
                plausible_session_ids = (
                    await session.execute(
                        select(GamingSession.id).where(
                            GamingSession.company_id == tenant.company_id,
                            GamingSession.shift_id == shift.id,
                            GamingSession.station_id == station.id,
                            GamingSession.package_id.is_(None),
                            GamingSession.package_price_minor_snapshot.is_(None),
                            GamingSession.package_duration_minutes_snapshot.is_(None),
                        )
                    )
                ).scalars().all()
        else:
            plausible_session_ids = (
                await session.execute(
                    select(GamingSession.id).where(
                        GamingSession.company_id == tenant.company_id,
                        GamingSession.station_id == station.id,
                        GamingSession.start_at
                        >= captured_started_at - timedelta(seconds=1),
                        GamingSession.start_at
                        <= captured_started_at + timedelta(seconds=1),
                    )
                )
            ).scalars().all()
        if plausible_audit_ids or plausible_session_ids:
            raise ConflictError(
                "Server session history remains in the captured shift or station, but "
                "no exact original action receipt proves which row belongs to this Start. "
                "The saved action was kept unchanged for support review."
            )
        return None, None, original_start_key, None, None

    assert gaming_session is not None
    assert shift is not None
    current_station = await session.get(Station, gaming_session.station_id)
    if (
        gaming_session.company_id != tenant.company_id
        or gaming_session.shift_id != shift.id
        or current_station is None
        or current_station.company_id != tenant.company_id
        or current_station.branch_id != shift.branch_id
    ):
        raise ConflictError(
            "The original gaming receipt points to a different company, branch, or "
            "shift. The saved action was kept unchanged."
        )

    if accepted_start is not None:
        assert stored_response is not None
        audited_actor_id = None
        if len(action_audits) == 1 and isinstance(action_audits[0].after, dict):
            raw_audited_actor_id = action_audits[0].after.get("opened_by")
            if raw_audited_actor_id is not None:
                try:
                    audited_actor_id = UUID(str(raw_audited_actor_id))
                except ValueError:
                    audited_actor_id = None
        original_actor_ids = {
            actor_id
            for actor_id in (
                accepted_start.user_id,
                gaming_session.opened_by,
                audited_actor_id,
            )
            if actor_id is not None
        }
        if (
            not original_actor_ids
            or len(original_actor_ids) != 1
            or stored_response.id != gaming_session.id
            or stored_response.station_id != station.id
            or (
                stored_response.shift_id is not None
                and stored_response.shift_id != shift.id
            )
            or not _same_utc_instant(stored_response.start_at, gaming_session.start_at)
        ):
            raise ConflictError(
                "The original gaming start receipt does not match the current server "
                "session. The saved action was kept unchanged."
            )

    if len(action_audits) > 1:
        raise ConflictError(
            "More than one server audit row claims this gaming action. The saved action "
            "was kept unchanged for support review."
        )
    start_audit = action_audits[0] if action_audits else None
    if start_audit is not None:
        if not _legacy_start_audit_matches_session(
            start_audit,
            gaming_session=gaming_session,
            shift=shift,
            station=station,
            captured_started_at=captured_started_at,
            original_start_key=original_start_key,
            package_id=payload.package_id,
            expected_rate_per_hour_minor=payload.expected_rate_per_hour_minor,
        ):
            raise ConflictError(
                "The original gaming audit does not exactly match the saved action and "
                "server session. The saved action was kept unchanged."
            )
    elif not _same_utc_instant(captured_started_at, gaming_session.start_at):
        raise ConflictError(
            "The original start receipt lacks exact captured-time audit provenance. "
            "The saved action was kept unchanged for support review."
        )

    if stored_response is None:
        assert start_audit is not None
        try:
            stored_response = SessionRead.model_validate(start_audit.after)
        except ValidationError as exc:
            raise ConflictError(
                "The original gaming audit lacks a complete initial session snapshot. "
                "The saved action was kept unchanged for support review."
            ) from exc

    recorded_package_id = (
        stored_response.package_id if stored_response is not None else payload.package_id
    )
    if recorded_package_id != payload.package_id:
        raise ConflictError(
            "The recovered server session uses a different package than the saved action. "
            "The saved action was kept unchanged."
        )
    if (
        gaming_session.package_id is not None
        and gaming_session.package_id != payload.package_id
    ):
        raise ConflictError(
            "The current server session package does not match the saved action. The "
            "saved action was kept unchanged."
        )
    if payload.package_id is None:
        expected_rate = payload.expected_rate_per_hour_minor
        assert expected_rate is not None
        if (
            is_package_billed(gaming_session)
            or stored_response.billing_mode != "hourly"
            or stored_response.rate_per_hour_minor != expected_rate
            or int(gaming_session.rate_per_hour_minor) != expected_rate
        ):
            raise ConflictError(
                "The recovered hourly session rate or billing mode does not match the "
                "saved Start. The action was kept unchanged for owner review."
            )
    stop_recovery_outcome = await _legacy_stop_recovery_outcome(
        session,
        gaming_session=gaming_session,
        captured_stopped_at=captured_stopped_at,
        original_local_action_id=payload.local_action_id,
        shift=shift,
    )
    return (
        gaming_session,
        proof_source,
        original_start_key,
        stop_recovery_outcome,
        stored_response,
    )


async def _validated_legacy_manual_order(
    session,
    *,
    reference_order_id: UUID,
    station: Station,
    local_action_id: UUID,
    tenant: TenantContext,
    recovered_session_id: UUID | None = None,
) -> tuple[Order, int, int, UUID, str, int]:
    """Lock and validate one traceable paid order used by legacy recovery."""
    reference_order = (
        await session.execute(
            select(Order).where(Order.id == reference_order_id).with_for_update()
        )
    ).scalar_one_or_none()
    if not reference_order or reference_order.company_id != tenant.company_id:
        raise NotFoundError("reference POS order not found")
    if (
        reference_order.branch_id != tenant.branch_id
        or reference_order.terminal_id != tenant.terminal_id
    ):
        raise BusinessRuleError(
            "The reference POS order must belong to the selected branch and terminal."
        )
    if reference_order.status != "paid":
        raise BusinessRuleError(
            "The reference POS order must be finalized and paid before it can resolve "
            "played gaming time."
        )
    if int(reference_order.total_minor) <= 0:
        raise BusinessRuleError(
            "The reference POS order has no positive bill and cannot resolve played "
            "gaming time."
        )
    if not reference_order.invoice_no or reference_order.invoice_issued_at is None:
        raise BusinessRuleError(
            "The reference POS order has no issued invoice and cannot resolve played "
            "gaming time. Finalize payment first."
        )
    reference_payment_total_minor = int(
        (
            await session.execute(
                select(func.coalesce(func.sum(Payment.amount_minor), 0)).where(
                    Payment.order_id == reference_order.id
                )
            )
        ).scalar_one()
    )
    if reference_payment_total_minor < int(reference_order.total_minor):
        raise BusinessRuleError(
            "The reference POS order does not have complete payment evidence and "
            "cannot resolve played gaming time."
        )
    settled_refunds = (
        (
            await session.execute(
                select(Refund)
                .where(Refund.order_id == reference_order.id)
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    reference_refunded_total_minor = sum(
        int(refund.amount_minor) for refund in settled_refunds
    )
    if reference_refunded_total_minor != 0:
        raise BusinessRuleError(
            "The reference POS order has a settled refund and cannot be linked as a "
            "fully paid legacy gaming bill. Nothing was changed."
        )
    compatible_service_type = _MENU_TYPE_FOR_STATION.get(station.type, "gaming")
    compatible_service_lines = (
        await session.execute(
            select(OrderLine.id, MenuItem.type, OrderLine.line_total_minor)
            .join(MenuItem, MenuItem.id == OrderLine.menu_item_id)
            .where(
                OrderLine.order_id == reference_order.id,
                OrderLine.voided_at.is_(None),
                OrderLine.qty > 0,
                OrderLine.line_total_minor > 0,
                MenuItem.company_id == tenant.company_id,
                MenuItem.type == compatible_service_type,
            )
            .order_by(OrderLine.created_at, OrderLine.id)
        )
    ).all()
    if not compatible_service_lines:
        raise BusinessRuleError(
            "The reference POS order has no non-voided paid service line compatible "
            "with this station. Use the invoice that actually billed this gaming "
            "or shisha session."
        )
    if len(compatible_service_lines) != 1:
        raise ConflictError(
            "The reference POS order has more than one compatible service line, so it "
            "cannot be linked to one saved gaming action without guessing."
        )
    compatible_service_line = compatible_service_lines[0]

    linked_session_ids = (
        await session.execute(
            select(GamingSession.id)
            .where(GamingSession.order_id == reference_order.id)
            .with_for_update()
        )
    ).scalars().all()
    if any(
        recovered_session_id is None or linked_id != recovered_session_id
        for linked_id in linked_session_ids
    ):
        raise ConflictError(
            "This POS order is already linked to a different gaming session. Use the "
            "invoice that belongs to this exact saved action."
        )
    prior_reference = (
        await session.execute(
            select(AuditLog.id)
            .where(
                AuditLog.company_id == tenant.company_id,
                AuditLog.action == "gaming_legacy_outbox_resolution",
                AuditLog.entity_id != str(local_action_id),
                AuditLog.after.contains(
                    {"reference_order_id": str(reference_order.id)}
                ),
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    if prior_reference is not None:
        raise ConflictError(
            "This POS order already resolves another legacy gaming action. Use a "
            "distinct traceable bill."
        )
    return (
        reference_order,
        reference_payment_total_minor,
        reference_refunded_total_minor,
        compatible_service_line.id,
        compatible_service_line.type,
        int(compatible_service_line.line_total_minor),
    )


def _legacy_hourly_captured_amount(
    *,
    captured_started_at: datetime,
    captured_stopped_at: datetime,
    rate_per_hour_minor: int,
) -> tuple[int, int]:
    elapsed_seconds = max(
        0.0,
        (captured_stopped_at - captured_started_at).total_seconds(),
    )
    billable_minutes = ceil(elapsed_seconds / 60) if elapsed_seconds > 0 else 0
    return (
        billable_minutes,
        session_amount_minor(billable_minutes, rate_per_hour_minor),
    )


def _original_start_semantic_companion(
    audit: AuditLog,
    *,
    canonical: AuditLog | None,
    original: SessionRead,
    original_start_key: str,
) -> bool:
    """Recognize one corroborating Start, never later use or a name-only match."""
    if canonical is None or not canonical.request_id or canonical.actor_user_id is None:
        return False
    expected = {
        "station_id": str(original.station_id),
        "shift_id": str(original.shift_id),
        "start_at": original.start_at.isoformat(),
        "timer_minutes": original.timer_minutes,
        "amount_minor": original.amount_minor,
        "status": original.status,
    }
    after = audit.after if isinstance(audit.after, dict) else {}
    created = canonical.after if isinstance(canonical.after, dict) else {}
    return all(
        (
            audit.action == "gaming_session_started",
            audit.company_id == canonical.company_id,
            audit.entity_type == canonical.entity_type == "GamingSession",
            audit.entity_id == canonical.entity_id == str(original.id),
            audit.operation_id == original_start_key,
            audit.client_action_id == canonical.client_action_id == original_start_key,
            audit.request_id == canonical.request_id,
            audit.actor_user_id == canonical.actor_user_id,
            canonical.terminal_id is not None,
            audit.terminal_id == canonical.terminal_id,
            audit.client_platform == canonical.client_platform == "android",
            audit.client_version_code == canonical.client_version_code,
            audit.client_was_offline is canonical.client_was_offline is True,
            audit.client_reported_at == canonical.client_reported_at,
            set(after) == set(expected),
            all(
                type(after.get(key)) is type(value) and after.get(key) == value
                for key, value in expected.items()
            ),
            all(
                type(created.get(key)) is type(value) and created.get(key) == value
                for key, value in expected.items()
                if key != "start_at"
            ),
        )
    )


async def _cancel_untouched_recovered_no_play(
    session,
    *,
    gaming_session: GamingSession,
    original_snapshot: SessionRead,
    payload: LegacyOutboxResolution,
    captured_stopped_at: datetime | None,
    tenant: TenantContext,
) -> None:
    """Cancel only an exact, untouched accepted Start under owner authority."""
    current = session_read(gaming_session)
    if (
        gaming_session.status not in {"active", "paused"}
        or gaming_session.station_id != payload.station_id
        or gaming_session.order_id is not None
        or gaming_session.end_at is not None
        or gaming_session.cancelled_at is not None
        or gaming_session.cancelled_by is not None
        or gaming_session.cancel_reason is not None
        or current.shift_id != original_snapshot.shift_id
        or current.station_id != original_snapshot.station_id
        or current.status != original_snapshot.status
        or not _same_utc_instant(current.start_at, original_snapshot.start_at)
        or current.customer_name != original_snapshot.customer_name
        or current.customer_phone != original_snapshot.customer_phone
        or current.timer_minutes != original_snapshot.timer_minutes
        or current.paused_minutes != original_snapshot.paused_minutes
        or current.paused_duration_ms != original_snapshot.paused_duration_ms
        or current.pause_version != original_snapshot.pause_version
        or current.billable_minutes != original_snapshot.billable_minutes
        or current.amount_minor != original_snapshot.amount_minor
        or current.rate_per_hour_minor != original_snapshot.rate_per_hour_minor
        or current.billing_mode != original_snapshot.billing_mode
        or current.package_id != original_snapshot.package_id
        or current.package_price_minor_snapshot != original_snapshot.package_price_minor_snapshot
        or current.package_duration_minutes_snapshot
        != original_snapshot.package_duration_minutes_snapshot
        or current.package_variant_snapshot != original_snapshot.package_variant_snapshot
        or current.package_station_type_snapshot != original_snapshot.package_station_type_snapshot
        or current.package_pricing_tier_snapshot != original_snapshot.package_pricing_tier_snapshot
        or current.extra_controllers != original_snapshot.extra_controllers
    ):
        raise ConflictError(
            "The recovered server session is not an untouched Start, so it cannot be "
            "cancelled as no-play. The saved action remains blocked for owner review."
        )

    extension_ids = (
        (
            await session.execute(
                select(GamingSessionExtension.id)
                .where(
                    GamingSessionExtension.company_id == tenant.company_id,
                    GamingSessionExtension.gaming_session_id == gaming_session.id,
                )
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    retained_audits = (
        (
            await session.execute(
                select(AuditLog).where(
                    AuditLog.company_id == tenant.company_id,
                    AuditLog.entity_type == "GamingSession",
                    AuditLog.entity_id == str(gaming_session.id),
                )
            )
        )
        .scalars()
        .all()
    )
    start_key = f"gaming-session-start:{payload.local_action_id}"
    creates = [row for row in retained_audits if row.action == "create"]
    canonical = (
        creates[0] if len(creates) == 1 and creates[0].client_action_id == start_key else None
    )
    post_start = [row for row in retained_audits if row.action != "create"]
    matching_companion = len(post_start) == 1 and _original_start_semantic_companion(
        post_start[0],
        canonical=canonical,
        original=original_snapshot,
        original_start_key=start_key,
    )
    contradictory_audits = (bool(creates) and canonical is None) or (
        bool(post_start) and not matching_companion
    )
    if extension_ids or contradictory_audits:
        raise ConflictError(
            "The recovered server session has extension, transfer, pause, stop, or "
            "billing evidence and cannot be cancelled as no-play. Nothing was changed."
        )

    cancelled_at = datetime.now(timezone.utc)
    before = current.model_dump(mode="json")
    gaming_session.status = "cancelled"
    gaming_session.end_at = cancelled_at
    gaming_session.billable_minutes = 0
    gaming_session.amount_minor = 0
    gaming_session.cancelled_at = cancelled_at
    gaming_session.cancelled_by = tenant.user_id
    gaming_session.cancel_reason = payload.reason
    session.add(
        AuditLog(
            actor_user_id=tenant.user_id,
            company_id=tenant.company_id,
            action="gaming_legacy_server_session_no_play_cancel",
            entity_type="GamingSession",
            entity_id=str(gaming_session.id),
            before=before,
            after={
                **session_read(gaming_session).model_dump(mode="json"),
                "local_action_id": str(payload.local_action_id),
                "owner_attestation": "confirmed_no_play",
                "captured_started_at": payload.captured_started_at.isoformat(),
                "captured_stopped_at": (
                    captured_stopped_at.isoformat()
                    if captured_stopped_at is not None
                    else None
                ),
            },
            terminal_id=tenant.terminal_id,
            reason=payload.reason,
        )
    )
    await session.flush()


def _requested_gaming_branch_id(
    tenant: TenantContext,
    requested_branch_id: UUID | None,
) -> UUID:
    branch_id = _current_gaming_branch_id(tenant)
    if requested_branch_id is not None and requested_branch_id != branch_id:
        raise NotFoundError("branch not found")
    return branch_id


async def _operational_station(
    session,
    *,
    company_id: UUID,
    branch_id: UUID,
    station_id: UUID,
    for_update: bool = False,
) -> Station | None:
    stmt = (
        select(Station)
        .join(Branch, Branch.id == Station.branch_id)
        .where(
            Station.id == station_id,
            Station.company_id == company_id,
            Station.branch_id == branch_id,
            Branch.company_id == company_id,
            Branch.deleted_at.is_(None),
        )
    )
    if for_update:
        stmt = stmt.with_for_update()
    return (await session.execute(stmt)).scalar_one_or_none()


async def _tenant_booking(
    session,
    *,
    company_id: UUID,
    branch_id: UUID,
    booking_id: UUID,
    for_update: bool = False,
) -> GamingBooking | None:
    stmt = (
        select(GamingBooking)
        .join(Station, Station.id == GamingBooking.station_id)
        .where(
            GamingBooking.id == booking_id,
            Station.company_id == company_id,
            Station.branch_id == branch_id,
        )
    )
    if for_update:
        stmt = stmt.with_for_update()
    return (await session.execute(stmt)).scalar_one_or_none()


@router.get("/stations", response_model=list[StationRead])
async def list_stations(
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.read")),
) -> list[StationRead]:
    branch_id = _current_gaming_branch_id(tenant)
    stmt = (
        select(Station)
        .join(Branch, Branch.id == Station.branch_id)
        .where(
            Station.company_id == tenant.company_id,
            Station.branch_id == branch_id,
            Branch.company_id == tenant.company_id,
            Branch.deleted_at.is_(None),
        )
    )
    rows = (await session.execute(stmt)).scalars().all()
    return [
        StationRead(
            id=r.id, branch_id=r.branch_id, code=r.code, name=r.name, type=r.type,
            rate_per_hour_minor=r.rate_per_hour_minor, is_active=r.is_active,
        )
        for r in rows
    ]


@router.post("/stations", response_model=StationRead, status_code=status.HTTP_201_CREATED)
async def create_station(
    payload: StationCreate,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.write")),
    x_pricing_token: str | None = Header(default=None, alias="X-Pricing-Token"),
) -> StationRead:
    require_pricing_unlock(x_pricing_token, tenant)
    branch_id = _requested_gaming_branch_id(tenant, payload.branch_id)
    branch = (
        await session.execute(
            select(Branch)
            .where(
                Branch.id == branch_id,
                Branch.company_id == tenant.company_id,
                Branch.deleted_at.is_(None),
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if branch is None:
        raise NotFoundError("branch not found")

    existing = (
        await session.execute(
            select(Station).where(
                Station.company_id == tenant.company_id, Station.code == payload.code
            )
        )
    ).scalar_one_or_none()
    if existing:
        raise ConflictError(f"a station with code '{payload.code}' already exists")

    st = Station(
        id=uuid4(),
        company_id=tenant.company_id,
        branch_id=branch_id,
        code=payload.code,
        name=payload.name,
        type=payload.type,
        rate_per_hour_minor=payload.rate_per_hour_minor,
        is_active=True,
        notes=payload.notes,
    )
    session.add(st)
    await session.flush()
    return StationRead(
        id=st.id, branch_id=st.branch_id, code=st.code, name=st.name, type=st.type,
        rate_per_hour_minor=st.rate_per_hour_minor, is_active=st.is_active,
    )


@router.patch("/stations/{station_id}", response_model=StationRead)
async def update_station(
    station_id: UUID,
    payload: StationUpdate,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.write")),
    x_pricing_token: str | None = Header(default=None, alias="X-Pricing-Token"),
) -> StationRead:
    if payload.rate_per_hour_minor is not None:
        require_pricing_unlock(x_pricing_token, tenant)
    branch_id = _current_gaming_branch_id(tenant)
    st = await _operational_station(
        session,
        company_id=tenant.company_id,
        branch_id=branch_id,
        station_id=station_id,
        for_update=True,
    )
    if not st:
        raise NotFoundError("station not found")
    for f, v in payload.model_dump(exclude_unset=True).items():
        setattr(st, f, v)
    await session.flush()
    return StationRead(
        id=st.id, branch_id=st.branch_id, code=st.code, name=st.name, type=st.type,
        rate_per_hour_minor=st.rate_per_hour_minor, is_active=st.is_active,
    )


@router.delete("/stations/{station_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_station(
    station_id: UUID,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.write")),
    x_pricing_token: str | None = Header(default=None, alias="X-Pricing-Token"),
):
    require_pricing_unlock(x_pricing_token, tenant)
    branch_id = _current_gaming_branch_id(tenant)
    st = await _operational_station(
        session,
        company_id=tenant.company_id,
        branch_id=branch_id,
        station_id=station_id,
        for_update=True,
    )
    if not st:
        raise NotFoundError("station not found")
    # Historical sessions reference stations for billing, GST, and audit trail.
    # Keep the row and hide it from active operations instead of breaking history.
    st.is_active = False
    await session.flush()


class StationServiceCapture(BaseModel):
    expected_branch_id: UUID
    expected_actor_user_id: UUID
    expected_terminal_id: UUID | None = None
    expected_service_at: datetime | None = None


class StationServiceReceipt(BaseModel):
    station_id: UUID
    branch_id: UUID
    serviced_at: datetime


@router.post("/stations/{station_id}/service", response_model=StationServiceReceipt)
async def record_station_service(
    station_id: UUID,
    payload: StationServiceCapture,
    request: Request,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("analytics.read", "gaming.write")),
) -> StationServiceReceipt:
    if not has_owner_role(tenant.roles):
        raise ForbiddenError("Only a business owner can record equipment service.")
    branch_id = _current_gaming_branch_id(tenant)
    if (
        payload.expected_branch_id != branch_id
        or payload.expected_actor_user_id != tenant.user_id
        or payload.expected_terminal_id != tenant.terminal_id
    ):
        raise ConflictError("The workspace changed. Reopen the station details and review it.")
    key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session, key=key, request_hash=request_hash,
        user_id=tenant.user_id, terminal_id=tenant.terminal_id,
    )
    station = await _operational_station(
        session, company_id=tenant.company_id, branch_id=branch_id,
        station_id=station_id, for_update=True,
    )
    if station is None:
        raise NotFoundError("station not found")
    if replay is not None:
        receipt = StationServiceReceipt.model_validate(replay["body"])
        if receipt.branch_id != branch_id:
            raise NotFoundError("station not found")
        return receipt

    retained_event = await session.scalar(
        station_service_events(tenant.company_id, branch_id, station_id).where(
            AuditLog.operation_id == key,
        )
    )
    if retained_event is not None:
        if (
            retained_event.actor_user_id != tenant.user_id
            or retained_event.terminal_id != tenant.terminal_id
            or retained_event.after.get("request_hash") != request_hash
        ):
            raise IdempotencyConflict("Service action key belongs to another request.")
        serviced_at = recorded_service_at(retained_event)
    else:
        current = await latest_station_service(session, tenant.company_id, branch_id, station_id)
        if payload.expected_service_at != current:
            raise ConflictError("The service record changed. Reopen the station details and review it.")
        serviced_at = datetime.now(timezone.utc)
        record_operation(
            session, company_id=tenant.company_id, actor_user_id=tenant.user_id,
            terminal_id=tenant.terminal_id, action=GAMING_STATION_SERVICE_ACTION,
            entity_type="Station", entity_id=station_id, operation_id=key,
            after={
                "branch_id": str(branch_id),
                "serviced_at": serviced_at.isoformat(),
                "request_hash": request_hash,
            },
        )
    receipt = StationServiceReceipt(station_id=station_id, branch_id=branch_id, serviced_at=serviced_at)
    await store_response(session, key=key, status_code=200, body=receipt.model_dump(mode="json"))
    return receipt


@router.get("/packages", response_model=list[GamingPackageRead])
async def list_packages(
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.read")),
    station_type: str | None = None,
) -> list[GamingPackageRead]:
    branch_id = _current_gaming_branch_id(tenant)
    stmt = select(GamingPackage).where(
        GamingPackage.company_id == tenant.company_id,
        GamingPackage.branch_id == branch_id,
        GamingPackage.deleted_at.is_(None),
        GamingPackage.is_active.is_(True),
    )
    if station_type:
        stmt = stmt.where(GamingPackage.station_type == station_type)
    stmt = stmt.order_by(
        GamingPackage.station_type, GamingPackage.variant, GamingPackage.sort_order
    )
    rows = (await session.execute(stmt)).scalars().all()
    return [
        GamingPackageRead(
            id=p.id,
            code=p.code,
            station_type=p.station_type,
            variant=p.variant,
            pricing_tier=p.pricing_tier,
            kind=p.kind,
            name=p.name,
            duration_minutes=p.duration_minutes,
            price_minor=p.price_minor,
            included_players=p.included_players,
            max_players=p.max_players,
        )
        for p in rows
    ]


@router.get("/sessions", response_model=list[SessionRead])
async def list_sessions(
    request: Request,
    session: SessionDep,
    status_filter: str | None = Query(default=None, alias="status"),
    unbilled_only: bool = Query(default=False),
    include_pos_linked_reviewable: bool = Query(default=False),
    limit: int = Query(default=80, ge=1, le=500),
    tenant: TenantContext = Depends(requires("gaming.read")),
) -> list[SessionRead]:
    if include_pos_linked_reviewable:
        if not unbilled_only:
            raise BusinessRuleError(
                "The Owner POS-linked review projection is available only with unbilled_only=true."
            )
        if tenant.branch_id is None or tenant.terminal_id is None:
            raise BusinessRuleError(
                "Select the exact branch and POS terminal holding the Gaming bill."
            )
        if not has_owner_role(tenant.roles):
            raise ForbiddenError(
                "Only an Owner can review Gaming charges that have reached POS."
            )
        await require_permission(session, tenant, "gaming.write")
        await require_permission(session, tenant, "pos.read")
        await require_permission(session, tenant, "pos.write")
        await require_permission(session, tenant, "pos.void")

    stmt = select(GamingSession).where(GamingSession.company_id == tenant.company_id)
    if tenant.branch_id is not None:
        stmt = stmt.join(Station, Station.id == GamingSession.station_id).where(
            Station.branch_id == tenant.branch_id
        )
    if status_filter:
        stmt = stmt.where(GamingSession.status == status_filter)
    include_cancelled_for_code21 = False
    if unbilled_only:
        unbilled_filter = or_(
            GamingSession.status.in_(("active", "paused")),
            (
                (GamingSession.status == "ended")
                & GamingSession.order_id.is_(None)
            ),
        )
        # Android Code 21 reconciles a local Stop overlay only
        # when the authoritative terminal row appears in this board pull. If
        # an owner cancelled that session from web, the ordinary unbilled
        # filter hid the cancellation forever and the tablet kept retrying the
        # already-resolved Stop. Narrow this compatibility projection to the
        # known shipped Code 21 client; Code 22+ performs an exact lookup for
        # missing local lifecycle IDs and web keeps the strict contract.
        client_platform = request.headers.get("X-Client-Platform", "").strip().lower()
        client_version_code = parse_client_version_code(
            request.headers.get("X-Client-Version-Code")
        )
        include_cancelled_for_code21 = (
            client_platform == "android" and client_version_code == 21
        )
        if include_cancelled_for_code21:
            unbilled_filter = or_(
                unbilled_filter,
                GamingSession.status == "cancelled",
            )
        stmt = stmt.where(unbilled_filter)
    if unbilled_only and include_cancelled_for_code21:
        # Never let compatibility history consume the limit before active or
        # ended-unbilled obligations. PostgreSQL orders False before True.
        stmt = stmt.order_by(
            (GamingSession.status == "cancelled").asc(),
            func.coalesce(
                GamingSession.cancelled_at,
                GamingSession.end_at,
                GamingSession.start_at,
            ).desc(),
        )
    else:
        stmt = stmt.order_by(GamingSession.start_at.desc())
    stmt = stmt.limit(limit)
    rows = list((await session.execute(stmt)).scalars().all())

    # The ordinary board always consumes the bound first. Only an explicitly
    # authorized Owner may use remaining capacity for current, financially
    # untouched POS-linked review work. Paid/issued/refunded history stays in
    # the refund and receipt surfaces and can never evict live Gaming work.
    if include_pos_linked_reviewable and len(rows) < limit and status_filter in {None, "ended"}:
        reviewable = (
            select(GamingSession)
            .join(Station, Station.id == GamingSession.station_id)
            .join(Order, Order.id == GamingSession.order_id)
            .join(Shift, Shift.id == Order.shift_id)
            .where(
                GamingSession.company_id == tenant.company_id,
                GamingSession.status == "ended",
                GamingSession.order_id.is_not(None),
                Station.company_id == tenant.company_id,
                Station.branch_id == tenant.branch_id,
                Order.company_id == tenant.company_id,
                Order.branch_id == tenant.branch_id,
                Order.terminal_id == tenant.terminal_id,
                Order.status == "held",
                Order.invoice_no.is_(None),
                Order.invoice_issued_at.is_(None),
                Order.irn.is_(None),
                Order.tip_minor == 0,
                Order.manual_discount_minor == 0,
                Order.points_redeemed_minor == 0,
                Shift.company_id == tenant.company_id,
                Shift.branch_id == tenant.branch_id,
                Shift.terminal_id == tenant.terminal_id,
                Shift.status == "open",
                Shift.closed_at.is_(None),
                ~exists(select(Payment.id).where(Payment.order_id == Order.id)),
                ~exists(select(Refund.id).where(Refund.order_id == Order.id)),
                ~exists(
                    select(MembershipBenefitReservation.id).where(
                        MembershipBenefitReservation.order_id == Order.id
                    )
                ),
            )
            .order_by(GamingSession.start_at.desc(), GamingSession.id.desc())
            .limit(limit - len(rows))
        )
        rows.extend((await session.execute(reviewable)).scalars().all())
    return [session_read(row) for row in rows]


@router.get("/sessions/{session_id}", response_model=SessionRead)
async def get_session(
    session_id: UUID,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.read")),
) -> SessionRead:
    """Return one authoritative session without relying on bounded history."""
    branch_id = _current_gaming_branch_id(tenant)
    gaming_session = (
        await session.execute(
            select(GamingSession)
            .join(Station, Station.id == GamingSession.station_id)
            .where(
                GamingSession.id == session_id,
                GamingSession.company_id == tenant.company_id,
                Station.company_id == tenant.company_id,
                Station.branch_id == branch_id,
            )
        )
    ).scalar_one_or_none()
    if gaming_session is None:
        raise NotFoundError("session not found")
    if gaming_session.status == "cancelled":
        relational_receipt = await _validated_relational_void_receipt(
            session, gaming_session
        )
        if int(gaming_session.participant_revision or 0) > 0:
            await _assert_participant_settlement_consistent(session, gaming_session)
            await _assert_package_amendment_consistent(session, gaming_session)
            if relational_receipt is None:
                _audit, receipt = await _participant_void_receipt(
                    session, gaming_session
                )
                return _session_read_with_void_identity(
                    gaming_session,
                    receipt_id=receipt.receipt_id,
                    idempotency_key=receipt.idempotency_key,
                    request_hash=receipt.request_hash,
                )
        if relational_receipt is not None:
            return _session_read_with_void_identity(
                gaming_session,
                receipt_id=relational_receipt.id,
                idempotency_key=relational_receipt.idempotency_key,
                request_hash=relational_receipt.request_hash,
            )
        audit_count = int(
            await session.scalar(
                select(func.count(AuditLog.id)).where(
                    AuditLog.company_id == gaming_session.company_id,
                    AuditLog.action == "gaming_session_voided",
                    AuditLog.entity_type == "GamingSession",
                    AuditLog.entity_id == str(gaming_session.id),
                )
            )
            or 0
        )
        if audit_count == 0:
            # Historical cancelled rows predate durable Void receipts. They
            # remain readable, but intentionally expose no command identity
            # and therefore cannot confirm a new client attempt.
            return session_read(gaming_session)
        audit, _request, response, request_hash = await _nonparticipant_void_receipt(
            session, gaming_session
        )
        if audit.operation_id is None:
            raise GamingBillingRepairRequiredError(
                "The non-participant Void receipt is missing its command identity."
            )
        return _session_read_with_void_identity(
            gaming_session,
            receipt_id=response.cancellation_receipt_id or audit.id,
            idempotency_key=audit.operation_id,
            request_hash=request_hash,
        )
    return session_read(gaming_session)


@router.post("/sessions/start", response_model=SessionRead, status_code=status.HTTP_201_CREATED)
async def start_session(
    payload: SessionStart,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionRead | JSONResponse:
    idempotency_key, request_hash = _gaming_idempotency_or_legacy_ios(request)
    existing_response = None
    if idempotency_key is not None:
        assert request_hash is not None
        rejected_response = await _durable_rejected_gaming_start_response(
            session,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            tenant=tenant,
        )
        if rejected_response is not None:
            return rejected_response
        existing_response = await check_or_reserve(
            session,
            key=idempotency_key,
            request_hash=request_hash,
            user_id=tenant.user_id,
            terminal_id=tenant.terminal_id,
        )
        if existing_response:
            if existing_response["status_code"] != status.HTTP_201_CREATED:
                raise ConflictError(
                    "The original Start has a non-success idempotency response but no "
                    "matching durable rejection receipt. Nothing was changed; contact "
                    "support for audit review."
                )
            return SessionRead.model_validate(existing_response["body"])

    server_now = datetime.now(timezone.utc)
    started_at = (
        _validated_offline_action_time(
            request=request,
            captured_at=payload.started_at,
            server_now=server_now,
            action_label="session start",
        )
        if payload.started_at is not None
        else server_now
    )

    # Canonical operational lock order is Station -> Shift -> GamingSession.
    # Serialise starts on the station before locking either terminal's shift so
    # distinct terminals cannot both pass the availability check and create
    # overlapping/unbilled sessions for one physical resource.
    branch_id = _current_gaming_branch_id(tenant)
    station = (
        await session.execute(
            select(Station)
            .where(
                Station.id == payload.station_id,
                Station.company_id == tenant.company_id,
                Station.branch_id == branch_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if not station:
        raise NotFoundError("station not found")
    if not station.is_active:
        if idempotency_key is not None and request_hash is not None:
            rejected_response = await _record_inactive_station_start_rejection(
                session,
                payload=payload,
                started_at=started_at,
                station=station,
                request=request,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                tenant=tenant,
            )
            if rejected_response is not None:
                return rejected_response
        raise BusinessRuleError("station is not active")
    await _require_terminal_purpose(
        session,
        tenant=tenant,
        allowed=_GAMING_SOURCE_TERMINAL_PURPOSES,
        invalid_message=(
            "This terminal is configured for Cafe POS and cannot start gaming "
            "sessions. Select the Gaming Area terminal."
        ),
    )
    if payload.package_id is None and station.type in FIXED_TARIFF_STATION_TYPES:
        raise BusinessRuleError(
            "This station requires a fixed-price tariff package. Refresh Gaming and "
            "choose a mode and duration; no session was started."
        )
    if (
        payload.package_id is None
        and payload.expected_rate_per_hour_minor is None
        and not _is_legacy_ios_online_request(request)
    ):
        raise BusinessRuleError(
            "expected_rate_per_hour_minor is required. Refresh Gaming and confirm "
            "the current station rate before starting the session."
        )
    shift = (
        await session.execute(
            select(Shift).where(Shift.id == payload.shift_id).with_for_update()
        )
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="starting a gaming session",
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )
    # Financial time cannot predate its owning shift. Permit one second only
    # for JSON/database timestamp precision at an immediately-following tap.
    shift_opened_at = shift.opened_at.astimezone(timezone.utc)
    if started_at < shift_opened_at - timedelta(seconds=1):
        raise BusinessRuleError(
            "Session start time cannot be before the owning shift opened. "
            "Nothing was changed; review the tablet's saved shift and session actions."
        )
    blocking = (
        await session.execute(
            select(GamingSession).where(
                GamingSession.company_id == tenant.company_id,
                GamingSession.station_id == payload.station_id,
                (
                    GamingSession.status.in_(("active", "paused"))
                    | (
                        (GamingSession.status == "ended")
                        & GamingSession.order_id.is_(None)
                    )
                ),
            ).order_by(GamingSession.start_at.desc()).limit(1)
        )
    ).scalar_one_or_none()
    if blocking and blocking.status == "ended":
        raise ConflictError(
            "station has a stopped session that must be sent to POS or cancelled first"
        )
    if blocking:
        raise ConflictError("station already has an active session")

    if (
        payload.package_id is None
        and payload.expected_rate_per_hour_minor is not None
        and int(station.rate_per_hour_minor) != payload.expected_rate_per_hour_minor
    ):
        raise ConflictError(
            "The station hourly rate changed after it was selected. Refresh Gaming "
            "and confirm the current rate before starting the session."
        )

    package: GamingPackage | None = None
    timer_minutes = payload.timer_minutes
    locked_in_amount_minor: int | None = None
    resolved_extra_controllers = 0
    if payload.package_id is not None:
        package = (
            await session.execute(
                select(GamingPackage)
                .where(GamingPackage.id == payload.package_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if (
            not package
            or package.company_id != tenant.company_id
            or package.branch_id != station.branch_id
            or package.deleted_at is not None
            or not package.is_active
        ):
            raise NotFoundError("package not found")
        if package.kind != "base":
            raise BusinessRuleError("only a base package can start a session")
        if package.pricing_tier != "standard":
            raise BusinessRuleError("this package is retired for new sessions")
        if package.station_type != station.type:
            raise BusinessRuleError("this package is not offered for this station type")
        # Presence is guaranteed by SessionStart's conditional validator.
        assert payload.expected_package_price_minor is not None
        assert payload.expected_package_duration_minutes is not None
        assert payload.expected_package_variant is not None
        _require_package_snapshot(
            package,
            expected_price_minor=payload.expected_package_price_minor,
            expected_duration_minutes=payload.expected_package_duration_minutes,
            expected_variant=payload.expected_package_variant,
        )
        timer_minutes = package.duration_minutes
        resolved_extra_controllers = resolve_package_extra_controllers(
            station_type=package.station_type,
            variant=package.variant,
            included_players=int(package.included_players),
            max_players=int(package.max_players),
            extra_controllers=payload.extra_controllers,
            player_count=payload.player_count,
        )
        locked_in_amount_minor = package.price_minor + extra_controller_surcharge_minor(
            extra_controllers=resolved_extra_controllers,
            duration_minutes=package.duration_minutes,
        )
    elif payload.extra_controllers or payload.player_count is not None:
        raise BusinessRuleError("player_count and extra_controllers require a package_id")

    _, directory_fence = await lock_customer_directory(
        session,
        company_id=tenant.company_id,
        captured_revision=payload.customer_directory_revision,
        captured_company_id=payload.customer_directory_company_id,
    )
    directory_revision: int | None = directory_fence.revision_to_persist
    if payload.customer_id is not None:
        customer = await get_selected_gaming_customer(
            session,
            company_id=tenant.company_id,
            customer_id=payload.customer_id,
        )
        if customer is None:
            # Deleted and foreign identities are deliberately indistinguishable.
            raise NotFoundError("customer not found")
        customer_name = customer.name
        customer_phone = customer.phone
    else:
        customer = (
            await resolve_gaming_customer(
                session,
                company_id=tenant.company_id,
                phone=payload.customer_phone,
                name=payload.customer_name,
            )
            if directory_fence.allows_identity_mutation
            else None
        )
        customer_name = payload.customer_name
        customer_phone = payload.customer_phone
    gs = GamingSession(
        id=uuid4(),
        company_id=tenant.company_id,
        station_id=payload.station_id,
        opened_by=tenant.user_id,
        shift_id=payload.shift_id,
        start_at=started_at,
        rate_per_hour_minor=station.rate_per_hour_minor,
        package_id=package.id if package else None,
        billing_mode="package" if package else "hourly",
        package_price_minor_snapshot=(int(package.price_minor) if package else None),
        package_duration_minutes_snapshot=(
            int(package.duration_minutes) if package else None
        ),
        package_variant_snapshot=(package.variant if package else None),
        package_station_type_snapshot=(package.station_type if package else None),
        package_pricing_tier_snapshot=(package.pricing_tier if package else None),
        extra_controllers=resolved_extra_controllers,
        amount_minor=locked_in_amount_minor,
        status="active",
        customer_name=customer_name,
        customer_phone=customer_phone,
        customer_id=customer.id if customer is not None else None,
        customer_identity_provenance=(
            "start_linked" if customer is not None else "start_unlinked"
        ),
        customer_directory_revision=directory_revision,
        timer_minutes=timer_minutes,
        tax_rate=station.tax_rate,
        sac_code=station.sac_code,
        rate_includes_tax=station.rate_includes_tax,
    )
    session.add(gs)
    await session.flush()
    record_operation(
        session, company_id=tenant.company_id, actor_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id, action="gaming_session_started",
        entity_type="GamingSession", entity_id=gs.id,
        operation_id=idempotency_key,
        after={"station_id": str(gs.station_id), "shift_id": str(gs.shift_id),
               "start_at": gs.start_at.isoformat(), "timer_minutes": gs.timer_minutes,
               "amount_minor": gs.amount_minor, "status": gs.status},
    )
    response = session_read(gs)
    if idempotency_key is not None:
        await store_response(
            session,
            key=idempotency_key,
            status_code=status.HTTP_201_CREATED,
            body=response.model_dump(mode="json"),
        )
    return response


async def _change_session_pause(
    session_id: UUID,
    payload: SessionPauseChange,
    session,
    request: Request,
    tenant: TenantContext,
    *,
    action: Literal["pause", "resume"],
) -> SessionRead:
    if request.headers.get("X-Offline-Captured", "").strip().lower() in {"true", "1", "yes"}:
        raise BusinessRuleError(
            "Pause and resume need a live connection so every screen agrees on play time. "
            "Reconnect, refresh Gaming, and try again. Nothing was changed."
        )
    key, request_hash = _require_idempotency(request)
    cached = await check_or_reserve(
        session,
        key=key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if cached:
        return SessionRead.model_validate(cached["body"])
    receipt = (
        await session.execute(
            select(GamingPauseEvent).where(
                GamingPauseEvent.company_id == tenant.company_id,
                GamingPauseEvent.idempotency_key == key,
            )
        )
    ).scalar_one_or_none()
    if receipt is not None:
        if (
            receipt.request_hash != request_hash
            or receipt.actor_user_id != tenant.user_id
            or receipt.terminal_id != tenant.terminal_id
            or receipt.gaming_session_id != session_id
            or receipt.action != action
        ):
            raise ConflictError(
                "This request identity already belongs to another pause action. Refresh Gaming."
            )
        result = SessionRead.model_validate(receipt.response)
        await store_response(session, key=key, status_code=200, body=result.model_dump(mode="json"))
        return result
    if action == "pause" and not get_settings().gaming_pause_enabled:
        raise BusinessRuleError(
            "Pause is not enabled yet. Update the active tablets first, then ask "
            "the owner to enable shared pause. Sessions can still be stopped and billed."
        )
    gs = (
        await session.execute(
            select(GamingSession)
            .where(GamingSession.id == session_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()
    if gs is None or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if station is None or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    shift = (
        await session.execute(select(Shift).where(Shift.id == gs.shift_id).with_for_update())
    ).scalar_one_or_none()
    require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
        operation=f"{action} a gaming session",
    )
    # ``gaming.write`` plus the exact open branch/terminal shift is the
    # authority for pause/resume.  The employee who opened the drawer is not
    # necessarily the employee supervising Gaming, and no money changes hands
    # at either transition.  The authenticated actor is still recorded in the
    # immutable pause event and audit log below.
    if payload.expected_pause_version != gs.pause_version:
        raise ConflictError(
            "This session's pause state changed on another screen. Refresh Gaming before trying again.",
            details={
                "issue": "pause_state_changed",
                "pause_version": gs.pause_version,
                "next_action": "Refresh Gaming and review the current session state.",
            },
        )
    expected_status = "active" if action == "pause" else "paused"
    if gs.status != expected_status:
        raise ConflictError(f"Cannot {action} a session that is {gs.status}. Refresh Gaming.")
    now = datetime.now(timezone.utc)
    if now < gs.start_at or (gs.last_pause_transition_at and now < gs.last_pause_transition_at):
        raise ConflictError(
            "The server clock is earlier than this session's recorded action. Ask the owner to check System Health."
        )
    before = session_read(gs).model_dump(mode="json")
    if action == "pause":
        gs.paused_at = now
        gs.status = "paused"
        gs.pause_version += 1
        gs.last_pause_transition_at = now
    else:
        if gs.paused_at is None:
            raise BusinessRuleError(
                "This older paused session has no recorded pause start time. "
                "Its duration cannot be guessed. Ask the owner to review and stop it."
            )
        finish_pause(gs, now)
        gs.status = "active"
    await session.flush()
    result = session_read(gs)
    body = result.model_dump(mode="json")
    session.add(
        GamingPauseEvent(
            id=uuid4(),
            company_id=tenant.company_id,
            gaming_session_id=gs.id,
            actor_user_id=tenant.user_id,
            terminal_id=tenant.terminal_id,
            action=action,
            reason=payload.reason,
            occurred_at=now,
            pause_version=gs.pause_version,
            idempotency_key=key,
            request_hash=request_hash,
            response=body,
        )
    )
    session.add(
        AuditLog(
            company_id=tenant.company_id,
            actor_user_id=tenant.user_id,
            terminal_id=tenant.terminal_id,
            action=f"gaming.session.{action}",
            entity_type="gaming_sessions",
            entity_id=str(gs.id),
            reason=payload.reason,
            before=before,
            after=body,
        )
    )
    await session.flush()
    await store_response(session, key=key, status_code=200, body=body)
    return result


@router.post("/sessions/{session_id}/pause", response_model=SessionRead)
async def pause_session(
    session_id: UUID,
    payload: SessionPauseChange,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionRead:
    return await _change_session_pause(
        session_id, payload, session, request, tenant, action="pause"
    )


@router.post("/sessions/{session_id}/resume", response_model=SessionRead)
async def resume_session(
    session_id: UUID,
    payload: SessionPauseChange,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionRead:
    return await _change_session_pause(
        session_id, payload, session, request, tenant, action="resume"
    )


@router.patch("/sessions/{session_id}/timer", response_model=SessionRead)
async def set_session_timer(
    session_id: UUID,
    payload: SessionTimerUpdate,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.write")),  # noqa: B008
) -> SessionRead:
    gs = (
        await session.execute(
            select(GamingSession)
            .where(GamingSession.id == session_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()
    if not gs or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    if gs.status not in ("active", "paused"):
        raise BusinessRuleError("session is not running")
    if is_package_billed(gs):
        raise BusinessRuleError(
            "A package session timer can only be extended with a paid extension package."
        )
    station = await session.get(Station, gs.station_id)
    if not station or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    shift = await session.get(Shift, gs.shift_id)
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="updating a gaming session timer",
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )
    gs.timer_minutes = payload.timer_minutes
    await session.flush()
    return session_read(gs)


@router.post("/sessions/{session_id}/extend-timer", response_model=SessionRead)
async def extend_session_timer(
    session_id: UUID,
    payload: SessionTimerExtend,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionRead:
    """Add time using a locked server clock and an explicit client snapshot."""
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return SessionRead.model_validate(existing_response["body"])

    gs = (
        await session.execute(
            select(GamingSession)
            .where(GamingSession.id == session_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()
    if not gs or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    if gs.status not in ("active", "paused"):
        raise BusinessRuleError("session is not running")
    if is_package_billed(gs):
        raise BusinessRuleError(
            "A package session timer can only be extended with a paid extension package."
        )

    station = await session.get(Station, gs.station_id)
    if not station or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    shift = await session.get(Shift, gs.shift_id)
    require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="extending a gaming session timer",
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )

    stored_timer = gs.timer_minutes
    if stored_timer != payload.expected_timer_minutes:
        raise ConflictError(
            "Session timer changed on another device. Refresh Gaming before adding time."
        )

    elapsed_minutes = billable_whole_minutes(gs, datetime.now(timezone.utc))
    timer_base = max(int(stored_timer or 0), elapsed_minutes)
    target_timer = timer_base + payload.additional_minutes
    if target_timer > 1440:
        raise BusinessRuleError(
            "Session timer cannot exceed 1440 minutes. Stop this session and start "
            "a new one if more time is needed."
        )

    gs.timer_minutes = target_timer
    record_operation(
        session, company_id=tenant.company_id, actor_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id, action="gaming_timer_extended",
        entity_type="GamingSession", entity_id=gs.id, operation_id=idempotency_key,
        before={"timer_minutes": stored_timer},
        after={"timer_minutes": target_timer, "additional_minutes": payload.additional_minutes,
               "gaming_session_id": str(gs.id)},
    )
    await session.flush()
    response = session_read(gs)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post("/sessions/{session_id}/transfer", response_model=SessionRead)
async def transfer_session(
    session_id: UUID,
    payload: SessionTransfer,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionRead:
    """Move a running session to an available station without repricing it."""
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return SessionRead.model_validate(existing_response["body"])

    # Lock the caller's exact source snapshot and target in global UUID order,
    # then compare the authoritative session under its own row lock. This both
    # prevents station-transfer deadlocks and refuses stale A -> B commands
    # after another device has already moved the session A -> C.
    station_ids = sorted(
        {payload.expected_source_station_id, payload.target_station_id},
        key=lambda value: value.int,
    )
    locked_stations = (
        await session.execute(
            select(Station)
            .where(Station.id.in_(station_ids))
            .order_by(Station.id)
            .with_for_update()
        )
    ).scalars().all()
    stations_by_id = {row.id: row for row in locked_stations}

    gs = (
        await session.execute(
            select(GamingSession)
            .where(GamingSession.id == session_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()
    if not gs or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    if gs.status not in ("active", "paused"):
        raise BusinessRuleError("session is not running")

    if gs.station_id != payload.expected_source_station_id:
        raise ConflictError(
            "Session was transferred on another device. Refresh Gaming and try again."
        )

    source = stations_by_id.get(payload.expected_source_station_id)
    target = stations_by_id.get(payload.target_station_id)
    if not source or source.company_id != tenant.company_id:
        raise NotFoundError("source station not found")
    if not target or target.company_id != tenant.company_id:
        raise NotFoundError("target station not found")
    if source.branch_id != target.branch_id:
        raise BusinessRuleError("Target station belongs to a different branch.")
    if tenant.branch_id is None or source.branch_id != tenant.branch_id:
        raise BusinessRuleError("Gaming session belongs to a different branch.")
    if source.type != target.type:
        raise BusinessRuleError("Transfer requires a station of the same type.")
    if not target.is_active:
        raise BusinessRuleError("Target station is not active.")

    shift = await session.get(Shift, gs.shift_id)
    require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="transferring a gaming session",
        resource_branch_id=source.branch_id,
        resource_name="gaming station",
    )

    if source.id != target.id:
        blocking = (
            await session.execute(
                select(GamingSession)
                .where(
                    GamingSession.company_id == tenant.company_id,
                    GamingSession.station_id == target.id,
                    GamingSession.id != gs.id,
                    or_(
                        GamingSession.status.in_(("active", "paused")),
                        (
                            (GamingSession.status == "ended")
                            & GamingSession.order_id.is_(None)
                        ),
                    ),
                )
                .order_by(GamingSession.start_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if blocking and blocking.status == "ended":
            raise ConflictError(
                "Target station has a stopped session awaiting POS or cancellation."
            )
        if blocking:
            raise ConflictError("Target station already has a running session.")
        record_operation(
            session,
            company_id=tenant.company_id,
            actor_user_id=tenant.user_id,
            terminal_id=tenant.terminal_id,
            action=GAMING_STATION_TRANSFER_ACTION,
            entity_type="GamingSession",
            entity_id=gs.id,
            operation_id=idempotency_key,
            before={"station_id": str(source.id)},
            after={
                "station_id": str(target.id),
                "play_elapsed_ms": _session_void_elapsed_ms(gs),
            },
        )
        # Deliberately change only station_id. Historical rate, package,
        # controller surcharge, timer, and source shift remain locked in.
        gs.station_id = target.id
        await session.flush()

    response = session_read(gs)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


def _require_expected_billing_revision(
    gs: GamingSession,
    expected: int | None,
    *,
    operation: str,
) -> None:
    current = _billing_revision(gs)
    if expected is None:
        if current > 0:
            raise ConflictError(
                f"{operation} requires the current billing revision. Refresh Gaming and retry."
            )
        return
    if expected != current:
        raise ConflictError(
            f"Session billing changed on another screen before {operation.lower()}. "
            "Refresh Gaming and retry."
        )


async def _package_amendment_receipt(
    session,
    gs: GamingSession,
    *,
    lock: bool = False,
) -> GamingSessionPackageAmendment | None:
    stmt = select(GamingSessionPackageAmendment).where(
        GamingSessionPackageAmendment.company_id == gs.company_id,
        GamingSessionPackageAmendment.gaming_session_id == gs.id,
    )
    if lock:
        stmt = stmt.with_for_update()
    return (await session.execute(stmt)).scalar_one_or_none()


async def _assert_package_amendment_consistent(
    session,
    gs: GamingSession,
    *,
    lock: bool = False,
) -> GamingSessionPackageAmendment | None:
    """Validate the one-way session projection against immutable amendment evidence."""
    receipt = await _package_amendment_receipt(session, gs, lock=lock)
    revision = _billing_revision(gs)
    projected = any(
        getattr(gs, field, None) is not None
        for field in (
            "effective_package_id",
            "effective_package_price_minor_snapshot",
            "effective_package_duration_minutes_snapshot",
            "effective_package_variant_snapshot",
            "effective_package_station_type_snapshot",
            "effective_package_pricing_tier_snapshot",
        )
    )
    if receipt is None:
        if revision != 0 or projected:
            raise GamingBillingRepairRequiredError(
                "The session's billing amendment projection has no immutable receipt. "
                "Stop, extension, participant changes, POS, and repair are blocked."
            )
        return None
    if revision != 1:
        raise GamingBillingRepairRequiredError(
            "A package amendment receipt exists but the billing revision is missing. "
            "Stop, extension, participant changes, POS, and repair are blocked."
        )
    if (
        int(receipt.original_package_price_minor)
        != int(gs.package_price_minor_snapshot or -1)
        or int(receipt.original_package_duration_minutes)
        != int(gs.package_duration_minutes_snapshot or -1)
        or receipt.original_package_variant != gs.package_variant_snapshot
        or receipt.original_package_station_type != gs.package_station_type_snapshot
        or receipt.original_package_pricing_tier
        != gs.package_pricing_tier_snapshot
        or int(receipt.target_package_price_minor)
        != int(gs.effective_package_price_minor_snapshot or -1)
        or int(receipt.target_package_duration_minutes)
        != int(gs.effective_package_duration_minutes_snapshot or -1)
        or receipt.target_package_variant != gs.effective_package_variant_snapshot
        or receipt.target_package_station_type
        != gs.effective_package_station_type_snapshot
        or receipt.target_package_pricing_tier
        != gs.effective_package_pricing_tier_snapshot
        or int(receipt.extra_controllers) != int(gs.extra_controllers or 0)
        or int(receipt.billing_revision) != revision
    ):
        raise GamingBillingRepairRequiredError(
            "The session's effective package does not match its immutable amendment receipt."
        )
    if (
        receipt.target_package_id is not None
        and gs.effective_package_id is not None
        and receipt.target_package_id != gs.effective_package_id
    ):
        raise GamingBillingRepairRequiredError(
            "The session's effective package identity does not match its amendment receipt."
        )

    expected_timer = int(receipt.timer_after_minutes)
    expected_amount = int(receipt.amount_after_minor)
    extension_rows = list(
        (
            await session.execute(
                select(GamingSessionExtension)
                .where(
                    GamingSessionExtension.company_id == gs.company_id,
                    GamingSessionExtension.gaming_session_id == gs.id,
                )
                .order_by(
                    GamingSessionExtension.created_at,
                    GamingSessionExtension.id,
                )
            )
        )
        .scalars()
        .all()
    )
    for extension in extension_rows:
        if (
            int(getattr(extension, "billing_revision", 0) or 0) != revision
            or int(extension.timer_before_minutes) != expected_timer
            or int(extension.amount_before_minor) != expected_amount
        ):
            raise GamingBillingRepairRequiredError(
                "The paid extension chain does not follow the effective amended package."
            )
        expected_timer = int(extension.timer_after_minutes)
        expected_amount = int(extension.amount_after_minor)
    if gs.timer_minutes is None or int(gs.timer_minutes) != expected_timer:
        raise GamingBillingRepairRequiredError(
            "The session timer no longer matches its amendment and extension receipts."
        )
    if gs.amount_minor is None or int(gs.amount_minor) != expected_amount:
        # Cancellation legitimately zeroes an amended, unbilled session. It
        # does not erase the immutable amendment/extension chain, so durable
        # retries must recognize the *evidenced* cancellation without treating
        # an arbitrary zero amount as a valid projection.
        evidenced_cancellation = (
            gs.status == "cancelled"
            and gs.amount_minor == 0
            and gs.billable_minutes == 0
            and gs.order_id is None
            and gs.cancelled_at is not None
            and gs.cancelled_by is not None
            and bool((gs.cancel_reason or "").strip())
            and int(gs.participant_revision or 0) == 0
        )
        if evidenced_cancellation and not await _has_participant_evidence(session, gs):
            return receipt
        settlement = (
            await session.execute(
                select(GamingParticipantSettlement).where(
                    GamingParticipantSettlement.company_id == gs.company_id,
                    GamingParticipantSettlement.gaming_session_id == gs.id,
                )
            )
        ).scalar_one_or_none()
        projected_amount = gs.amount_minor
        if gs.status == "cancelled" and int(gs.participant_revision or 0) > 0:
            await _assert_participant_settlement_consistent(session, gs)
            _audit, void_receipt = await _participant_void_receipt(session, gs)
            projected_amount = void_receipt.original.amount_minor
        if (
            settlement is None
            or int(settlement.base_amount_minor) != expected_amount
            or projected_amount is None
            or int(settlement.amount_after_minor) != int(projected_amount)
        ):
            raise GamingBillingRepairRequiredError(
                "The session amount no longer matches its amendment and settlement receipts."
            )
    return receipt


def _package_amendment_clock(
    request: Request,
    payload: SessionPackageAmend,
    gs: GamingSession,
) -> tuple[datetime, int, str]:
    now = datetime.now(timezone.utc)
    if payload.expected_pause_version != int(gs.pause_version or 0):
        raise ConflictError(
            "Pause state changed before the package amendment. Refresh Gaming and retry."
        )
    if gs.status == "paused" and getattr(gs, "paused_at", None) is None:
        raise GamingBillingRepairRequiredError(
            "This paused session has no authoritative pause boundary, so it cannot be repriced safely."
        )
    if payload.occurred_at is None:
        return now, play_elapsed_ms(gs, now), "server"
    occurred_at = _validated_offline_action_time(
        request=request,
        captured_at=payload.occurred_at,
        server_now=now,
        action_label="package amendment",
        minimum_at=gs.start_at,
    )
    last_pause = getattr(gs, "last_pause_transition_at", None)
    if last_pause is not None and occurred_at < last_pause:
        raise ConflictError(
            "The package amendment predates a later pause or resume. Refresh Gaming."
        )
    meter = play_elapsed_ms(gs, occurred_at)
    if meter != int(payload.play_elapsed_ms):
        raise ConflictError(
            "The amendment play meter does not match the authoritative session clock. Refresh Gaming."
        )
    return occurred_at, meter, "offline_capture"


@router.post("/sessions/{session_id}/amend-package", response_model=SessionRead)
async def amend_session_package(
    session_id: UUID,
    payload: SessionPackageAmend,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionRead:
    """Replace one untouched 60-minute PS5 base tariff with its 30-minute tariff."""
    key, request_hash = _require_idempotency(request)
    cached = await check_or_reserve(
        session,
        key=key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if cached:
        return SessionRead.model_validate(cached["body"])

    # Read the immutable receipt without locking first so a reused key can be
    # rejected before consulting a different session. If this is a durable
    # replay, lock the session *before* the receipt, matching Stop/Extend and
    # avoiding a receipt->session / session->receipt deadlock.
    durable = (
        await session.execute(
            select(GamingSessionPackageAmendment)
            .where(
                GamingSessionPackageAmendment.company_id == tenant.company_id,
                GamingSessionPackageAmendment.idempotency_key == key,
            )
        )
    ).scalar_one_or_none()
    if durable is not None:
        if (
            durable.gaming_session_id != session_id
            or durable.request_hash != request_hash
            or durable.amended_by != tenant.user_id
            or durable.terminal_id != tenant.terminal_id
        ):
            raise ConflictError(
                "Idempotency-Key already belongs to a different package amendment."
            )
        gs = (
            await session.execute(
                select(GamingSession)
                .where(GamingSession.id == session_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if gs is None or gs.company_id != tenant.company_id:
            raise NotFoundError("session not found")
        durable = await _package_amendment_receipt(session, gs, lock=True)
        if (
            durable is None
            or durable.idempotency_key != key
            or durable.request_hash != request_hash
            or durable.amended_by != tenant.user_id
            or durable.terminal_id != tenant.terminal_id
        ):
            raise ConflictError(
                "Idempotency-Key already belongs to a different package amendment."
            )
        station = await session.get(Station, gs.station_id)
        shift = await session.get(Shift, gs.shift_id)
        if (
            station is None
            or station.company_id != tenant.company_id
            or station.branch_id != tenant.branch_id
            or shift is None
            or shift.company_id != tenant.company_id
            or shift.branch_id != tenant.branch_id
            or shift.terminal_id != tenant.terminal_id
        ):
            raise NotFoundError("session not found")
        await _assert_package_amendment_consistent(session, gs, lock=True)
        response = session_read(gs)
        await store_response(
            session,
            key=key,
            status_code=status.HTTP_200_OK,
            body=response.model_dump(mode="json"),
        )
        return response

    gs = (
        await session.execute(
            select(GamingSession).where(GamingSession.id == session_id).with_for_update()
        )
    ).scalar_one_or_none()
    if gs is None or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    shift = (
        await session.execute(select(Shift).where(Shift.id == gs.shift_id).with_for_update())
    ).scalar_one_or_none()
    if station is None or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    shift = require_operational_shift_scope(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="amending a gaming package",
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )
    if shift.status != "open":
        raise BusinessRuleError("The source shift must be open to amend a package.")
    if gs.status not in ("active", "paused") or gs.end_at is not None:
        raise BusinessRuleError("Only a running session can be amended.")
    if gs.order_id is not None:
        raise BusinessRuleError("A session already linked to POS cannot be amended.")
    if station.type != "ps5" or not is_package_billed(gs):
        raise BusinessRuleError("Only a fixed-price PS5 package can be amended.")
    _require_complete_package_billing_snapshot(gs, operation="amended")
    await _assert_package_amendment_consistent(session, gs, lock=True)
    if (
        payload.expected_timer_minutes != 60
        or int(gs.timer_minutes or 0) != payload.expected_timer_minutes
        or int(gs.amount_minor or -1) != payload.expected_amount_minor
        or payload.expected_participant_revision != 0
        or int(gs.participant_revision or 0) != payload.expected_participant_revision
        or payload.expected_billing_revision != 0
        or _billing_revision(gs) != payload.expected_billing_revision
    ):
        raise ConflictError(
            "Session time, amount, participant list, or billing revision changed. Refresh Gaming."
        )
    if int(gs.package_duration_minutes_snapshot or 0) != 60:
        raise BusinessRuleError("Only an original 60-minute PS5 booking can be changed to 30 minutes.")
    original_variant = str(gs.package_variant_snapshot or "")
    if (
        original_variant not in _PS5_30M_AMENDMENT_TARGETS
        or original_variant not in _PS5_60M_AMENDMENT_SOURCES
        or gs.package_station_type_snapshot != "ps5"
        or gs.package_pricing_tier_snapshot != "standard"
        or int(gs.package_price_minor_snapshot or -1)
        != _PS5_60M_AMENDMENT_SOURCES[original_variant].price_minor
        or gs.package_id is None
    ):
        raise BusinessRuleError("The original package is not an eligible published PS5 tariff.")

    extension_exists = bool(
        (
            await session.execute(
                select(exists().where(
                    GamingSessionExtension.company_id == tenant.company_id,
                    GamingSessionExtension.gaming_session_id == gs.id,
                ))
            )
        ).scalar_one()
    )
    if extension_exists:
        raise BusinessRuleError("A session with a paid extension cannot be amended.")
    if await _has_participant_evidence(session, gs):
        raise BusinessRuleError("A session with saved friend presence cannot be amended.")

    target = (
        await session.execute(
            select(GamingPackage)
            .where(GamingPackage.id == payload.target_package_id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if (
        target is None
        or target.company_id != tenant.company_id
        or target.branch_id != station.branch_id
    ):
        raise NotFoundError("package not found")
    spec = _PS5_30M_AMENDMENT_TARGETS[original_variant]
    if target.deleted_at is not None or not target.is_active:
        raise BusinessRuleError("The selected 30-minute package is no longer active.")
    if (
        target.code != spec.code
        or target.kind != spec.kind
        or target.station_type != spec.station_type
        or target.variant != spec.variant
        or target.pricing_tier != spec.pricing_tier
        or int(target.duration_minutes) != spec.duration_minutes
        or int(target.price_minor) != spec.price_minor
    ):
        raise ConflictError(
            "The selected package no longer matches the published 30-minute tariff."
        )
    if (
        payload.expected_target_price_minor != spec.price_minor
        or payload.expected_target_duration_minutes != spec.duration_minutes
        or payload.expected_target_variant != spec.variant
    ):
        raise ConflictError(
            "The selected 30-minute package changed after it was reviewed. Refresh Gaming."
        )

    occurred_at, meter, timing_source = _package_amendment_clock(request, payload, gs)
    if meter >= 1_800_000:
        raise BusinessRuleError(
            "A 60-minute booking can be changed to 30 minutes only before 30:00 of played time."
        )
    controller_surcharge = extra_controller_surcharge_minor(
        extra_controllers=int(gs.extra_controllers or 0),
        duration_minutes=30,
    )
    original_amount = int(gs.package_price_minor_snapshot) + extra_controller_surcharge_minor(
        extra_controllers=int(gs.extra_controllers or 0),
        duration_minutes=60,
    )
    if int(gs.amount_minor or -1) != original_amount:
        raise GamingBillingRepairRequiredError(
            "The original 60-minute amount does not match its locked package and controller price."
        )
    amended_amount = int(target.price_minor) + controller_surcharge
    receipt = GamingSessionPackageAmendment(
        id=uuid4(),
        company_id=tenant.company_id,
        gaming_session_id=gs.id,
        original_package_id=gs.package_id,
        original_package_price_minor=int(gs.package_price_minor_snapshot),
        original_package_duration_minutes=int(gs.package_duration_minutes_snapshot),
        original_package_variant=original_variant,
        original_package_station_type=str(gs.package_station_type_snapshot),
        original_package_pricing_tier=str(gs.package_pricing_tier_snapshot),
        target_package_id=target.id,
        target_package_code=target.code,
        target_package_name=target.name,
        target_package_price_minor=int(target.price_minor),
        target_package_duration_minutes=int(target.duration_minutes),
        target_package_variant=target.variant,
        target_package_station_type=target.station_type,
        target_package_pricing_tier=target.pricing_tier,
        extra_controllers=int(gs.extra_controllers or 0),
        controller_surcharge_minor=controller_surcharge,
        timer_before_minutes=60,
        timer_after_minutes=30,
        amount_before_minor=original_amount,
        amount_after_minor=amended_amount,
        occurred_at=occurred_at,
        play_elapsed_ms=meter,
        timing_source=timing_source,
        pause_version=int(gs.pause_version or 0),
        participant_revision=0,
        billing_revision_before=0,
        billing_revision=1,
        idempotency_key=key,
        request_hash=request_hash,
        amended_by=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    session.add(receipt)
    # Insert the receipt while the locked session still exposes the exact
    # pre-amendment state checked by the database scope trigger. The projection
    # update follows in the same transaction and rolls the receipt back if it fails.
    await session.flush()
    gs.billing_revision = 1
    gs.effective_package_id = target.id
    gs.effective_package_price_minor_snapshot = int(target.price_minor)
    gs.effective_package_duration_minutes_snapshot = int(target.duration_minutes)
    gs.effective_package_variant_snapshot = target.variant
    gs.effective_package_station_type_snapshot = target.station_type
    gs.effective_package_pricing_tier_snapshot = target.pricing_tier
    gs.timer_minutes = 30
    gs.amount_minor = amended_amount
    session.add(
        AuditLog(
            actor_user_id=tenant.user_id,
            company_id=tenant.company_id,
            action="gaming_session_package_amended",
            entity_type="GamingSessionPackageAmendment",
            entity_id=str(receipt.id),
            before={
                "timer_minutes": 60,
                "amount_minor": original_amount,
                "billing_revision": 0,
            },
            after={
                "timer_minutes": 30,
                "amount_minor": amended_amount,
                "billing_revision": 1,
                "target_package_id": str(target.id),
                "play_elapsed_ms": meter,
                "timing_source": timing_source,
            },
            terminal_id=tenant.terminal_id,
        )
    )
    await session.flush()
    response = session_read(gs)
    await store_response(
        session,
        key=key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post("/sessions/{session_id}/extend", response_model=SessionRead)
async def extend_session_with_package(
    session_id: UUID,
    payload: SessionExtend,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionRead:
    """Add a paid extension package on top of a running package session.

    Only for sessions that started with a base package — open-ended sessions
    have no fixed price to extend and just keep running (use the plain timer
    endpoint above to move their reminder alarm instead).
    """
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return SessionRead.model_validate(existing_response["body"])

    # The immutable extension ledger outlives the generic idempotency cache.
    # If an operator retries the same durable action after that cache row was
    # purged, recognize the already-applied charge before checking whether the
    # session is still running (it may since have been stopped and sent to POS).
    durable_replay = (
        await session.execute(
            select(GamingSessionExtension)
            .where(
                GamingSessionExtension.company_id == tenant.company_id,
                GamingSessionExtension.idempotency_key == idempotency_key,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if durable_replay is not None:
        replay_matches = (
            durable_replay.gaming_session_id == session_id
            and int(durable_replay.timer_before_minutes)
            == payload.expected_timer_minutes
            and int(durable_replay.amount_before_minor)
            == payload.expected_amount_minor
            and int(durable_replay.package_price_minor)
            == payload.expected_package_price_minor
            and int(durable_replay.duration_minutes)
            == payload.expected_package_duration_minutes
            and durable_replay.package_variant == payload.expected_package_variant
            and int(getattr(durable_replay, "billing_revision", 0) or 0)
            == int(payload.expected_billing_revision or 0)
            and (
                durable_replay.package_id is None
                or durable_replay.package_id == payload.package_id
            )
        )
        if not replay_matches:
            raise ConflictError(
                "Idempotency-Key already belongs to a different gaming extension. "
                "The session was not charged again."
            )
        if durable_replay.created_by != tenant.user_id:
            raise ConflictError(
                "This saved gaming extension belongs to a different employee. "
                "The session was not charged again."
            )

        replay_session = (
            await session.execute(
                select(GamingSession)
                .where(GamingSession.id == session_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if not replay_session or replay_session.company_id != tenant.company_id:
            raise NotFoundError("session not found")
        replay_station = await session.get(Station, replay_session.station_id)
        replay_shift = await session.get(Shift, replay_session.shift_id)
        if (
            not replay_station
            or replay_station.company_id != tenant.company_id
            or replay_station.branch_id != tenant.branch_id
            or not replay_shift
            or replay_shift.company_id != tenant.company_id
            or replay_shift.branch_id != tenant.branch_id
            or replay_shift.terminal_id != tenant.terminal_id
        ):
            raise NotFoundError("session not found")
        if (
            replay_session.timer_minutes is None
            or replay_session.amount_minor is None
            or int(replay_session.timer_minutes)
            < int(durable_replay.timer_after_minutes)
            or int(replay_session.amount_minor)
            < int(durable_replay.amount_after_minor)
        ):
            raise GamingBillingRepairRequiredError(
                "The immutable extension receipt exists, but the session total no longer "
                "contains that charge. A protected owner must repair this session; it was "
                "not charged again."
            )
        _require_expected_billing_revision(
            replay_session,
            payload.expected_billing_revision,
            operation="Extension",
        )
        await _assert_package_amendment_consistent(
            session, replay_session, lock=True
        )
        response = session_read(replay_session)
        await store_response(
            session,
            key=idempotency_key,
            status_code=status.HTTP_200_OK,
            body=response.model_dump(mode="json"),
        )
        return response

    # Different idempotency keys represent distinct purchased extensions.
    # Lock the session before reading its current totals so concurrent devices
    # apply their increments serially instead of both writing from the same
    # stale amount/timer snapshot and losing one purchase.
    gs = (
        await session.execute(
            select(GamingSession).where(GamingSession.id == session_id).with_for_update()
        )
    ).scalar_one_or_none()
    if not gs or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")

    # Establish exact tenant/branch/terminal ownership before returning the
    # only error code Android may treat as proof that this durable action was
    # never charged. Validation/idempotency/ledger conflicts intentionally use
    # their ordinary non-discard-safe codes.
    station = await session.get(Station, gs.station_id)
    shift = await session.get(Shift, gs.shift_id)
    if (
        not station
        or station.company_id != tenant.company_id
        or station.branch_id != tenant.branch_id
        or not shift
        or shift.company_id != tenant.company_id
        or shift.branch_id != tenant.branch_id
        or shift.terminal_id != tenant.terminal_id
    ):
        raise NotFoundError("session not found")
    if gs.order_id is not None:
        raise _extension_not_applied(
            gs,
            reason_code="session_already_linked_to_pos",
            message="This session is already linked to a POS order.",
        )
    _require_expected_billing_revision(
        gs,
        payload.expected_billing_revision,
        operation="Extension",
    )
    await _assert_package_amendment_consistent(session, gs, lock=True)
    if gs.status not in ("active", "paused"):
        raise _extension_not_applied(
            gs,
            reason_code="session_not_running",
            message="The session is no longer running.",
        )
    if shift.status != "open":
        raise _extension_not_applied(
            gs,
            reason_code="source_shift_closed",
            message=f"The source shift is {shift.status}.",
        )
    if not is_package_billed(gs):
        raise _extension_not_applied(
            gs,
            reason_code="session_not_package_billed",
            message="This session has no base package to extend.",
        )
    if gs.timer_minutes is None or gs.amount_minor is None:
        raise _extension_not_applied(
            gs,
            reason_code="session_totals_incomplete",
            message=(
                "This package session is missing its locked timer or billed amount; "
                "a protected owner must review it."
            ),
        )
    if (
        int(gs.timer_minutes) != payload.expected_timer_minutes
        or int(gs.amount_minor) != payload.expected_amount_minor
    ):
        raise _extension_not_applied(
            gs,
            reason_code="session_snapshot_stale",
            message="Session time or billed amount changed on another device.",
        )
    if not has_complete_package_snapshot(gs):
        raise _extension_not_applied(
            gs,
            reason_code="session_package_snapshot_incomplete",
            message=(
                "The session's locked package evidence is incomplete; a protected "
                "owner must review it."
            ),
        )
    if gs.package_station_type_snapshot != station.type:
        raise _extension_not_applied(
            gs,
            reason_code="session_station_type_mismatch",
            message="The session's locked package station type no longer matches.",
        )

    extension = (
        await session.execute(
            select(GamingPackage)
            .where(GamingPackage.id == payload.package_id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if extension is None:
        raise _extension_not_applied(
            gs,
            reason_code="extension_package_missing",
            message="The selected extension package no longer exists.",
        )
    if (
        extension.company_id != tenant.company_id
        or extension.branch_id != station.branch_id
    ):
        # A package from another tenant/branch is a scope violation, never
        # discard proof for a local durable action.
        raise NotFoundError("package not found")
    if extension.deleted_at is not None or not extension.is_active:
        raise _extension_not_applied(
            gs,
            reason_code="extension_package_retired",
            message="The selected extension package is no longer active.",
        )
    if extension.kind != "extension":
        raise _extension_not_applied(
            gs,
            reason_code="package_kind_incompatible",
            message="The selected package is not an extension package.",
        )
    if extension.station_type != station.type:
        raise _extension_not_applied(
            gs,
            reason_code="package_station_type_incompatible",
            message="The selected extension is not offered for this station type.",
        )
    effective_variant = _effective_package_value(gs, "package_variant_snapshot")
    effective_tier = _effective_package_value(gs, "package_pricing_tier_snapshot")
    if extension.variant != effective_variant:
        raise _extension_not_applied(
            gs,
            reason_code="package_variant_incompatible",
            message="The extension does not match the session's original package variant.",
        )
    if (
        effective_tier is not None
        and extension.pricing_tier != effective_tier
    ):
        raise _extension_not_applied(
            gs,
            reason_code="package_pricing_tier_incompatible",
            message="The extension does not match the session's original pricing tier.",
        )
    if (
        int(extension.price_minor) != payload.expected_package_price_minor
        or int(extension.duration_minutes)
        != payload.expected_package_duration_minutes
        or extension.variant != payload.expected_package_variant
    ):
        raise _extension_not_applied(
            gs,
            reason_code="extension_package_snapshot_stale",
            message="The selected extension package changed after it was reviewed.",
        )

    timer_before = int(gs.timer_minutes or 0)
    timer_after = timer_before + int(extension.duration_minutes)
    if timer_after > 1440:
        raise _extension_not_applied(
            gs,
            reason_code="session_timer_limit",
            message="The session timer cannot exceed 1440 minutes.",
        )
    extra_surcharge = extra_controller_surcharge_delta_minor(
        extra_controllers=gs.extra_controllers,
        duration_before_minutes=timer_before,
        duration_after_minutes=timer_after,
    )
    amount_before = int(gs.amount_minor)
    extension_total = int(extension.price_minor) + extra_surcharge
    amount_after = amount_before + extension_total
    session.add(
        GamingSessionExtension(
            id=uuid4(),
            company_id=tenant.company_id,
            gaming_session_id=gs.id,
            package_id=extension.id,
            package_name=extension.name,
            package_variant=extension.variant,
            station_type=extension.station_type,
            duration_minutes=int(extension.duration_minutes),
            package_price_minor=int(extension.price_minor),
            controller_surcharge_minor=extra_surcharge,
            total_minor=extension_total,
            timer_before_minutes=timer_before,
            timer_after_minutes=timer_after,
            amount_before_minor=amount_before,
            amount_after_minor=amount_after,
            idempotency_key=idempotency_key,
            billing_revision=_billing_revision(gs),
            created_by=tenant.user_id,
        )
    )
    gs.amount_minor = amount_after
    gs.timer_minutes = timer_after
    await session.flush()
    response = session_read(gs)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


def _participant_base_player_count(gs: GamingSession) -> int:
    variant = str(getattr(gs, "package_variant_snapshot", "") or "").lower()
    if variant == "single":
        return 1
    if variant == "dual":
        return 2 + int(gs.extra_controllers or 0)
    raise BusinessRuleError("Friends can join only a PS5 Single or Dual package session.")


async def _participant_rows(session, gs: GamingSession, *, lock: bool = False):
    stmt = (
        select(GamingSessionParticipant)
        .where(
            GamingSessionParticipant.company_id == gs.company_id,
            GamingSessionParticipant.gaming_session_id == gs.id,
        )
        .order_by(GamingSessionParticipant.join_revision, GamingSessionParticipant.id)
    )
    if lock:
        stmt = stmt.with_for_update()
    return list((await session.execute(stmt)).scalars().all())


def _participant_state(gs: GamingSession, rows: list[GamingSessionParticipant]) -> SessionParticipantStateRead:
    active = sum(row.left_at is None for row in rows)
    base = _participant_base_player_count(gs)
    return SessionParticipantStateRead(
        session_id=gs.id,
        participant_revision=int(gs.participant_revision or 0),
        active_friend_count=active,
        current_player_count=base + active,
        participants=[
            SessionParticipantRead(
                id=row.id,
                participant_identity_id=row.participant_identity_id,
                customer_id=row.customer_id,
                guest_name=row.guest_name,
                joined_at=row.joined_at,
                joined_play_elapsed_ms=int(row.joined_play_elapsed_ms),
                left_at=row.left_at,
                left_play_elapsed_ms=(int(row.left_play_elapsed_ms) if row.left_play_elapsed_ms is not None else None),
                join_revision=int(row.join_revision),
                leave_revision=(int(row.leave_revision) if row.leave_revision is not None else None),
            )
            for row in rows
        ],
    )


def _anonymous_participant_client_guard(
    request: Request,
    state: SessionParticipantStateRead,
) -> None:
    client_platform = request.headers.get("X-Client-Platform", "").strip().lower()
    client_version = parse_client_version_code(request.headers.get("X-Client-Version-Code"))
    if (
        client_platform == "android"
        and (client_version is None or client_version < 47)
        and any(participant.customer_id is None for participant in state.participants)
    ):
        raise ClientUpgradeRequiredError(
            "Update this tablet before loading an anonymous gaming player.",
            details={"minimum_supported_version_code": 47},
        )


async def _lock_participant_context(session, *, session_id: UUID, tenant: TenantContext, operation: str):
    gs = (
        await session.execute(select(GamingSession).where(GamingSession.id == session_id).with_for_update())
    ).scalar_one_or_none()
    if gs is None or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if station is None or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    shift = (
        await session.execute(select(Shift).where(Shift.id == gs.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_operational_shift_scope(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation=operation,
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )
    if shift.status != "open":
        raise GamingSourceShiftClosedError(
            "The source shift is closed. Participant changes are blocked until the session is reconciled."
        )
    if station.type != "ps5" or not is_package_billed(gs):
        raise BusinessRuleError("Friends can join only a running fixed-price PS5 package session.")
    _require_complete_package_billing_snapshot(gs, operation="changed")
    amendment = await _assert_package_amendment_consistent(session, gs, lock=True)
    return gs, station, shift, amendment


def _participant_action_clock(request: Request, payload, gs: GamingSession, *, label: str) -> tuple[datetime, int, str]:
    now = datetime.now(timezone.utc)
    if payload.occurred_at is None:
        return now, play_elapsed_ms(gs, now), "server"
    occurred_at = _validated_offline_action_time(
        request=request,
        captured_at=payload.occurred_at,
        server_now=now,
        action_label=label,
        minimum_at=gs.start_at,
    )
    if payload.expected_pause_version != int(gs.pause_version or 0):
        raise ConflictError("Pause state changed after this participant action was captured. Refresh Gaming.")
    last_pause = getattr(gs, "last_pause_transition_at", None)
    if last_pause is not None and occurred_at < last_pause:
        raise ConflictError("Participant action predates a later pause or resume. Refresh Gaming.")
    meter = play_elapsed_ms(gs, occurred_at)
    if meter != int(payload.play_elapsed_ms):
        raise ConflictError("Participant play meter does not match the authoritative session clock. Refresh Gaming.")
    return occurred_at, meter, "offline_capture"


def _require_participant_revision(gs: GamingSession, expected: int) -> None:
    if int(gs.participant_revision or 0) != expected:
        raise ConflictError("Participant list changed on another screen. Refresh Gaming and retry.")


def _require_monotonic_participant_meter(rows: list[GamingSessionParticipant], meter: int) -> None:
    latest = max(
        (
            int(row.left_play_elapsed_ms if row.left_play_elapsed_ms is not None else row.joined_play_elapsed_ms)
            for row in rows
        ),
        default=0,
    )
    if meter < latest:
        raise ConflictError("Participant action is older than an action already saved. Upload the session outbox in order.")


@router.get("/sessions/{session_id}/participants", response_model=SessionParticipantStateRead)
async def get_session_participants(
    session_id: UUID,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.read")),
) -> SessionParticipantStateRead:
    gs = await session.get(GamingSession, session_id)
    if gs is None or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if station is None or station.branch_id != tenant.branch_id:
        raise NotFoundError("session not found")
    rows = await _participant_rows(session, gs)
    state = _participant_state(gs, rows)
    _anonymous_participant_client_guard(request, state)
    return state


@router.post("/sessions/{session_id}/participants/join", response_model=SessionParticipantStateRead)
async def join_session_participant(
    session_id: UUID,
    payload: SessionParticipantJoin,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionParticipantStateRead:
    key, request_hash = _require_idempotency(request)
    cached = await check_or_reserve(session, key=key, request_hash=request_hash, user_id=tenant.user_id, terminal_id=tenant.terminal_id)
    if cached:
        response = SessionParticipantStateRead.model_validate(cached["body"])
        _anonymous_participant_client_guard(request, response)
        return response
    durable = (
        await session.execute(select(GamingSessionParticipant).where(GamingSessionParticipant.company_id == tenant.company_id, GamingSessionParticipant.join_idempotency_key == key).with_for_update())
    ).scalar_one_or_none()
    if durable is not None:
        if durable.gaming_session_id != session_id or durable.join_request_hash != request_hash or durable.joined_by != tenant.user_id or durable.joined_terminal_id != tenant.terminal_id:
            raise ConflictError("Idempotency key was already used for a different participant action.")
        response = SessionParticipantStateRead.model_validate(durable.join_response)
        _anonymous_participant_client_guard(request, response)
        await store_response(
            session,
            key=key,
            status_code=status.HTTP_200_OK,
            body=response.model_dump(mode="json"),
        )
        return response
    gs, _station, _shift, amendment = await _lock_participant_context(session, session_id=session_id, tenant=tenant, operation="adding a gaming participant")
    if gs.status != "active":
        if gs.status == "paused":
            raise BusinessRuleError("Resume the session before adding a friend.")
        raise BusinessRuleError("Friends can join only while the session is active and unbilled.")
    if gs.order_id is not None:
        raise BusinessRuleError("This session is already linked to POS.")
    _require_participant_revision(gs, payload.expected_participant_revision)
    rows = await _participant_rows(session, gs, lock=True)
    current_state = _participant_state(gs, rows)
    _anonymous_participant_client_guard(request, current_state)
    base_count = _participant_base_player_count(gs)
    active_count = sum(row.left_at is None for row in rows)
    if base_count + active_count >= 4:
        raise BusinessRuleError("This PS5 session already has the maximum four players.")
    customer = None
    if payload.customer_id is not None or payload.customer_phone:
        _, fence = await lock_customer_directory(
            session,
            company_id=tenant.company_id,
            captured_revision=payload.customer_directory_revision,
            captured_company_id=payload.customer_directory_company_id,
        )
        require_current_customer_directory(fence)
    if payload.customer_id is not None:
        customer = await get_selected_gaming_customer(session, company_id=tenant.company_id, customer_id=payload.customer_id)
        if customer is None:
            raise NotFoundError("saved customer not found")
    elif payload.customer_phone:
        # A pre-identity client represented the deliberate "Add new friend"
        # flow as name + phone. Preserve that queued-wire contract. Anonymous
        # guests use guest_name and never reach customer resolution/creation.
        customer = await find_unique_gaming_customer_by_phone(
            session, company_id=tenant.company_id, phone=payload.customer_phone
        )
        if (
            customer is None
            and payload.participant_identity_id is None
            and payload.customer_name
            and payload.guest_name is None
        ):
            customer = await resolve_gaming_customer(
                session,
                company_id=tenant.company_id,
                phone=payload.customer_phone,
                name=payload.customer_name,
            )
        if customer is None:
            raise NotFoundError("phone does not identify one saved customer; join as a guest instead")
        customer = await get_selected_gaming_customer(
            session, company_id=tenant.company_id, customer_id=customer.id
        )
        if customer is None:
            raise NotFoundError("saved customer no longer exists")
    if customer is not None and (
        customer.id == gs.customer_id
        or any(row.customer_id == customer.id and row.left_at is None for row in rows)
    ):
        raise BusinessRuleError("This customer is already playing in the session.")
    if customer is not None:
        # Customer-backed attendance has one canonical identity for its whole
        # lifetime. This matches the 0088 backfill and prevents a caller from
        # splitting one player's minimum charge across arbitrary UUIDs.
        if (
            payload.participant_identity_id is not None
            and payload.participant_identity_id != customer.id
        ):
            raise ConflictError("A saved customer must use its canonical participant identity.")
        participant_identity_id = customer.id
    else:
        participant_identity_id = payload.participant_identity_id or uuid4()
        # A guest must not squat a real customer UUID. Otherwise a later
        # customer-backed join could become unreconcilable at settlement.
        colliding_customer_id = (
            await session.execute(
                select(Customer.id)
                .where(
                    Customer.company_id == tenant.company_id,
                    Customer.id == participant_identity_id,
                )
                .with_for_update()
            )
        ).scalar_one_or_none()
        if colliding_customer_id is not None:
            raise ConflictError("A guest participant identity cannot use a saved customer id.")
    prior_identity_rows = [
        row for row in rows
        if row.participant_identity_id == participant_identity_id
    ]
    if prior_identity_rows:
        if any(row.left_at is None for row in prior_identity_rows):
            raise BusinessRuleError("This player is already active in the session.")
        prior_customer_ids = {row.customer_id for row in prior_identity_rows}
        if prior_customer_ids != {customer.id if customer is not None else None}:
            raise ConflictError("A rejoin cannot change the player's saved-customer link.")
    occurred_at, meter, source = _participant_action_clock(request, payload, gs, label="participant join")
    if amendment is not None and occurred_at <= amendment.occurred_at:
        raise ConflictError(
            "This participant action was captured before the package amendment. "
            "Upload session actions in order and retry."
        )
    _require_monotonic_participant_meter(rows, meter)
    gs.participant_revision = int(gs.participant_revision or 0) + 1
    row = GamingSessionParticipant(
        id=uuid4(), company_id=tenant.company_id, gaming_session_id=gs.id,
        participant_identity_id=participant_identity_id,
        customer_id=customer.id if customer is not None else None,
        guest_name=(payload.guest_name or payload.customer_name) if customer is None else None,
        joined_at=occurred_at, joined_play_elapsed_ms=meter,
        join_timing_source=source, joined_by=tenant.user_id,
        joined_terminal_id=tenant.terminal_id, join_revision=gs.participant_revision,
        join_idempotency_key=key, join_request_hash=request_hash, join_response={},
    )
    session.add(row)
    session.add(AuditLog(
        actor_user_id=tenant.user_id, company_id=tenant.company_id,
        action="gaming_participant_joined", entity_type="GamingSessionParticipant",
        entity_id=str(row.id), before=None,
        after={"gaming_session_id": str(gs.id), "participant_identity_id": str(participant_identity_id), "customer_id": str(customer.id) if customer is not None else None, "play_elapsed_ms": meter, "participant_revision": int(gs.participant_revision)},
        terminal_id=tenant.terminal_id,
    ))
    rows.append(row)
    response = _participant_state(gs, rows)
    _anonymous_participant_client_guard(request, response)
    row.join_response = response.model_dump(mode="json")
    await session.flush()
    await store_response(session, key=key, status_code=status.HTTP_200_OK, body=row.join_response)
    return response


@router.post("/sessions/{session_id}/participants/{participant_id}/leave", response_model=SessionParticipantStateRead)
async def leave_session_participant(
    session_id: UUID,
    participant_id: UUID,
    payload: SessionParticipantLeave,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionParticipantStateRead:
    key, request_hash = _require_idempotency(request)
    cached = await check_or_reserve(session, key=key, request_hash=request_hash, user_id=tenant.user_id, terminal_id=tenant.terminal_id)
    if cached:
        response = SessionParticipantStateRead.model_validate(cached["body"])
        _anonymous_participant_client_guard(request, response)
        return response
    durable = (
        await session.execute(select(GamingSessionParticipant).where(GamingSessionParticipant.company_id == tenant.company_id, GamingSessionParticipant.leave_idempotency_key == key).with_for_update())
    ).scalar_one_or_none()
    if durable is not None:
        if durable.gaming_session_id != session_id or durable.id != participant_id or durable.leave_request_hash != request_hash or durable.left_by != tenant.user_id or durable.left_terminal_id != tenant.terminal_id:
            raise ConflictError("Idempotency key was already used for a different participant action.")
        response = SessionParticipantStateRead.model_validate(durable.leave_response)
        _anonymous_participant_client_guard(request, response)
        await store_response(
            session,
            key=key,
            status_code=status.HTTP_200_OK,
            body=response.model_dump(mode="json"),
        )
        return response
    gs, _station, _shift, amendment = await _lock_participant_context(session, session_id=session_id, tenant=tenant, operation="removing a gaming participant")
    if gs.status not in ("active", "paused") or gs.order_id is not None:
        raise BusinessRuleError("Friends can leave only while the session is running and unbilled.")
    _require_participant_revision(gs, payload.expected_participant_revision)
    rows = await _participant_rows(session, gs, lock=True)
    _anonymous_participant_client_guard(request, _participant_state(gs, rows))
    row = next((candidate for candidate in rows if candidate.id == participant_id), None)
    if row is None:
        raise NotFoundError("participant not found")
    if row.left_at is not None:
        raise ConflictError("This friend already left. Refresh Gaming.")
    occurred_at, meter, source = _participant_action_clock(request, payload, gs, label="participant leave")
    if amendment is not None and occurred_at <= amendment.occurred_at:
        raise ConflictError(
            "This participant action was captured before the package amendment. "
            "Upload session actions in order and retry."
        )
    _require_monotonic_participant_meter(rows, meter)
    if meter < int(row.joined_play_elapsed_ms):
        raise ConflictError("Leave cannot precede the saved join.")
    gs.participant_revision = int(gs.participant_revision or 0) + 1
    row.left_at = occurred_at
    row.left_play_elapsed_ms = meter
    row.leave_timing_source = source
    row.left_by = tenant.user_id
    row.left_terminal_id = tenant.terminal_id
    row.leave_revision = gs.participant_revision
    row.leave_idempotency_key = key
    row.leave_request_hash = request_hash
    response = _participant_state(gs, rows)
    row.leave_response = response.model_dump(mode="json")
    session.add(AuditLog(
        actor_user_id=tenant.user_id, company_id=tenant.company_id,
        action="gaming_participant_left", entity_type="GamingSessionParticipant",
        entity_id=str(row.id),
        before={"left_at": None},
        after={"gaming_session_id": str(gs.id), "customer_id": str(row.customer_id), "play_elapsed_ms": meter, "participant_revision": int(gs.participant_revision)},
        terminal_id=tenant.terminal_id,
    ))
    await session.flush()
    await store_response(session, key=key, status_code=status.HTTP_200_OK, body=row.leave_response)
    return response


def _participant_totals(rows: list[GamingSessionParticipant]) -> dict[UUID, tuple[int, int, UUID | None]]:
    totals: dict[UUID, tuple[int, int]] = {}
    for row in rows:
        if row.left_play_elapsed_ms is None:
            raise GamingBillingRepairRequiredError("Participant presence is still open; billing cannot be verified.")
        elapsed = int(row.left_play_elapsed_ms) - int(row.joined_play_elapsed_ms)
        prior_ms, prior_count, prior_customer_id = totals.get(
            row.participant_identity_id, (0, 0, row.customer_id)
        )
        if prior_customer_id != row.customer_id:
            raise GamingBillingRepairRequiredError("Participant identity changed its customer link.")
        totals[row.participant_identity_id] = (prior_ms + elapsed, prior_count + 1, row.customer_id)
    return totals


def _void_request_reason_matches(
    gs: GamingSession,
    request: SessionCancel,
    audit: AuditLog,
    *,
    request_hash: str,
) -> bool:
    """Keep the raw command reason distinct from its immutable policy explanation."""
    if request.reason is not None:
        return request.reason == gs.cancel_reason
    facts = audit.business_details if isinstance(audit.business_details, dict) else {}
    elapsed_ms = facts.get("server_play_elapsed_ms")
    return (
        gs.cancel_reason == _VOID_WITHOUT_USER_REASON
        and audit.reason == gs.cancel_reason
        and facts.get("reason") == gs.cancel_reason
        and facts.get("user_reason_supplied") is False
        and type(elapsed_ms) is int
        and 0 <= elapsed_ms < _VOID_REASON_REQUIRED_AFTER_MS
        and facts.get("reason_required_after_ms") == _VOID_REASON_REQUIRED_AFTER_MS
        and facts.get("pre_stop_status") in {"active", "paused", "ended"}
        and _session_void_elapsed_ms(gs) == elapsed_ms
        and facts.get("request") == request.model_dump(mode="json")
        and facts.get("idempotency_key") == audit.operation_id
        and facts.get("request_hash") == request_hash
    )


async def _participant_void_receipt(session, gs: GamingSession) -> tuple[AuditLog, ParticipantVoidReceipt]:
    rows = list((await session.execute(select(AuditLog).where(
        AuditLog.company_id == gs.company_id,
        AuditLog.action == "gaming_session_voided",
        AuditLog.entity_type == "GamingSession",
        AuditLog.entity_id == str(gs.id),
    ))).scalars().all())
    if len(rows) != 1:
        raise GamingBillingRepairRequiredError("The cancelled participant session requires one immutable Void receipt.")
    audit = rows[0]
    try:
        receipt = ParticipantVoidReceipt.model_validate(audit.after)
    except ValidationError as exc:
        raise GamingBillingRepairRequiredError("The participant Void receipt is incomplete or inconsistent.") from exc
    original, request, response = receipt.original, receipt.request, receipt.response
    facts = audit.business_details if isinstance(audit.business_details, dict) else {}
    reviewed_amount_minor = original.amount_minor
    reviewed_participant_revision = original.participant_revision
    if facts.get("pre_stop_status") in {"active", "paused"}:
        # Atomic Void reviews the running projection, before Stop closes player
        # intervals and adds their charge. Bind it to that immutable Stop receipt.
        settlement = (await session.execute(select(GamingParticipantSettlement).where(
            GamingParticipantSettlement.company_id == gs.company_id,
            GamingParticipantSettlement.gaming_session_id == gs.id,
            GamingParticipantSettlement.id == original.settlement_id,
        ))).scalar_one_or_none()
        if (
            settlement is None
            or settlement.stop_idempotency_key != receipt.idempotency_key
            or settlement.stop_request_hash != receipt.request_hash
            or settlement.settled_by != audit.actor_user_id
            or settlement.terminal_id != audit.terminal_id
            or settlement.settled_at != gs.cancelled_at
            or settlement.settled_at != original.end_at
            or int(settlement.participant_revision) != original.participant_revision
            or int(settlement.amount_after_minor) != original.amount_minor
        ):
            raise GamingBillingRepairRequiredError(
                "The running participant Void does not match its atomic Stop receipt."
            )
        reviewed_participant_revision = int(settlement.participant_revision_before)
        reviewed_amount_minor = int(settlement.base_amount_minor) if is_package_billed(gs) else None
    if (
        gs.status != "cancelled" or gs.order_id is not None
        or gs.amount_minor != 0 or gs.billable_minutes != 0
        or gs.cancelled_at is None or gs.cancelled_by is None or not (gs.cancel_reason or "").strip()
        or audit.actor_user_id != gs.cancelled_by or audit.terminal_id is None
        or audit.operation_id != receipt.idempotency_key or audit.reason != gs.cancel_reason
        or audit.created_at != gs.cancelled_at
        or not _void_request_reason_matches(gs, request, audit, request_hash=receipt.request_hash)
        or request.expected_amount_minor != reviewed_amount_minor
        or request.expected_participant_revision != reviewed_participant_revision
        or request.expected_billing_revision != original.billing_revision
        or original.station_id != gs.station_id or original.shift_id != gs.shift_id
        or original.start_at != gs.start_at or original.end_at != gs.end_at
        or original.timer_minutes != gs.timer_minutes
        or original.participant_revision != int(gs.participant_revision or 0)
        or original.billing_revision != _billing_revision(gs)
        or original.billable_minutes != billable_whole_minutes(gs, gs.end_at)
        or original.amount_minor != original.settlement_amount_minor
        or original.participant_revision != original.settlement_revision
        or response.id != gs.id or response.station_id != gs.station_id or response.shift_id != gs.shift_id
        or response.status != "cancelled" or response.order_id is not None
        or response.amount_minor != 0 or response.billable_minutes != 0
        or response.cancel_reason != gs.cancel_reason or response.end_at != gs.end_at
        or response.start_at != gs.start_at or response.timer_minutes != gs.timer_minutes
        or facts.get("voided_amount_minor") != original.amount_minor
        or facts.get("amount_after_void_minor") != 0
        or facts.get("original_billable_minutes") != original.billable_minutes
        or facts.get("attendance_retained") is not True
        or facts.get("reason") != gs.cancel_reason
        or type(facts.get("added_player_interval_count")) is not int
        or response.participant_revision != original.participant_revision
        or response.billing_revision != original.billing_revision
        or response.cancellation_receipt_id != receipt.receipt_id
        or response.cancellation_idempotency_key != receipt.idempotency_key
        or response.cancellation_request_hash != receipt.request_hash
    ):
        raise GamingBillingRepairRequiredError("The participant Void receipt does not match the cancelled session projection.")
    return audit, receipt


async def _nonparticipant_void_receipt(
    session,
    gs: GamingSession,
) -> tuple[AuditLog, SessionCancel, SessionRead, str]:
    """Validate the immutable command identity for a non-participant Void."""
    rows = list((await session.execute(select(AuditLog).where(
        AuditLog.company_id == gs.company_id,
        AuditLog.action == "gaming_session_voided",
        AuditLog.entity_type == "GamingSession",
        AuditLog.entity_id == str(gs.id),
    ))).scalars().all())
    if len(rows) != 1:
        raise GamingBillingRepairRequiredError(
            "The cancelled session requires one immutable Void receipt."
        )
    audit = rows[0]
    facts = audit.business_details if isinstance(audit.business_details, dict) else {}
    try:
        original_request = SessionCancel.model_validate(facts.get("request"))
        response = SessionRead.model_validate(audit.after)
    except ValidationError as exc:
        raise GamingBillingRepairRequiredError(
            "The non-participant Void receipt is incomplete or inconsistent."
        ) from exc
    request_hash = facts.get("request_hash")
    if (
        gs.status != "cancelled"
        or gs.cancelled_at is None
        or gs.cancelled_by is None
        or gs.order_id is not None
        or gs.amount_minor != 0
        or gs.billable_minutes != 0
        or not isinstance(request_hash, str)
        or len(request_hash) != 64
        or audit.operation_id is None
        or audit.actor_user_id != gs.cancelled_by
        or audit.terminal_id is None
        or audit.created_at != gs.cancelled_at
        or audit.reason != gs.cancel_reason
        or response.id != gs.id
        or response.status != "cancelled"
        or response.order_id is not None
        or response.amount_minor != 0
        or response.billable_minutes != 0
        or response.cancel_reason != gs.cancel_reason
        or facts.get("reason") != gs.cancel_reason
        or facts.get("idempotency_key") != audit.operation_id
        or not _void_request_reason_matches(gs, original_request, audit, request_hash=request_hash)
    ):
        raise GamingBillingRepairRequiredError(
            "The non-participant Void receipt does not match the cancelled session projection."
        )
    return audit, original_request, response, request_hash


def _session_read_with_void_identity(
    gs: GamingSession,
    *,
    receipt_id: UUID,
    idempotency_key: str,
    request_hash: str,
) -> SessionRead:
    """Project current state plus one validated immutable Void identity."""
    if (
        gs.status != "cancelled"
        or gs.cancelled_at is None
        or gs.cancelled_by is None
        or not (gs.cancel_reason or "").strip()
        or not idempotency_key.strip()
        or len(request_hash) != 64
    ):
        raise GamingBillingRepairRequiredError(
            "The cancelled session is missing canonical Void evidence."
        )
    return session_read(gs).model_copy(
        update={
            "cancellation_receipt_id": receipt_id,
            "cancellation_idempotency_key": idempotency_key,
            "cancellation_request_hash": request_hash,
        }
    )


async def _validated_relational_void_receipt(
    session,
    gs: GamingSession,
) -> GamingVoidReceipt | None:
    """Validate the immutable 0093 receipt before exposing it through SessionRead."""
    rows = list(
        (
            await session.execute(
                select(GamingVoidReceipt).where(
                    GamingVoidReceipt.company_id == gs.company_id,
                    GamingVoidReceipt.gaming_session_id == gs.id,
                )
            )
        ).scalars()
    )
    if not rows:
        return None
    if len(rows) != 1:
        raise GamingBillingRepairRequiredError(
            "The cancelled session has conflicting immutable Void receipts."
        )
    receipt = rows[0]
    request = receipt.request_payload if isinstance(receipt.request_payload, dict) else {}
    response = receipt.response_payload if isinstance(receipt.response_payload, dict) else {}
    response_receipt_id = response.get("receipt_id") or response.get(
        "cancellation_receipt_id"
    )
    if (
        gs.status != "cancelled"
        or gs.order_id is not None
        or gs.amount_minor != 0
        or gs.billable_minutes != 0
        or gs.cancelled_at is None
        or gs.cancelled_by is None
        or receipt.actor_user_id != gs.cancelled_by
        or receipt.voided_at != gs.cancelled_at
        or receipt.reason != gs.cancel_reason
        or receipt.session_billing_revision != _billing_revision(gs)
        or receipt.session_participant_revision != int(gs.participant_revision or 0)
        or receipt.retained_order_id != getattr(gs, "retained_addon_order_id", None)
        or str(response_receipt_id) != str(receipt.id)
        or not receipt.idempotency_key.strip()
        or len(receipt.request_hash) != 64
    ):
        raise GamingBillingRepairRequiredError(
            "The relational Void receipt does not match the cancelled session projection."
        )
    if receipt.mode == "linked_pos":
        if (
            request.get("reason") != gs.cancel_reason
            or str(request.get("session_id")) != str(gs.id)
            or str(response.get("session_id")) != str(gs.id)
            or str(response.get("source_order_id")) != str(receipt.source_order_id)
            or "retained_order_id" not in response
            or str(response.get("retained_order_id"))
            != str(receipt.retained_order_id)
            or response.get("session_status") != "cancelled"
        ):
            raise GamingBillingRepairRequiredError(
                "The linked POS Void receipt does not match its canonical request."
            )
    elif receipt.mode == "unlinked_addons":
        try:
            original_request = SessionCancel.model_validate(request)
        except ValidationError as exc:
            raise GamingBillingRepairRequiredError(
                "The retained add-on Void request is incomplete or inconsistent."
            ) from exc
        if original_request.model_dump(mode="json") != request:
            raise GamingBillingRepairRequiredError(
                "The retained add-on Void request is not its canonical saved command."
            )
        reason_matches = original_request.reason == gs.cancel_reason
        if original_request.reason is None:
            # A missing user reason is valid only with the original under-30
            # audit proof, not merely a duration inferred after cancellation.
            audits = list((await session.execute(select(AuditLog).where(
                AuditLog.company_id == gs.company_id,
                AuditLog.action == "gaming_session_voided",
                AuditLog.entity_type == "GamingSession",
                AuditLog.entity_id == str(gs.id),
            ))).scalars().all())
            if len(audits) != 1:
                raise GamingBillingRepairRequiredError(
                    "The retained add-on Void requires one immutable policy audit."
                )
            audit = audits[0]
            audit_after = audit.after if isinstance(audit.after, dict) else {}
            audit_response = (
                audit_after.get("response") if int(gs.participant_revision or 0) > 0
                else audit_after
            )
            reason_matches = (
                audit.actor_user_id == receipt.actor_user_id
                and audit.terminal_id == receipt.terminal_id
                and audit.operation_id == receipt.idempotency_key
                and audit.created_at == receipt.voided_at
                and audit_response == response
                and _void_request_reason_matches(
                    gs, original_request, audit, request_hash=receipt.request_hash
                )
            )
        if (
            not reason_matches
            or request.get("expected_order_id") is not None
            or str(response.get("id")) != str(gs.id)
            or response.get("status") != "cancelled"
            or str(response.get("retained_addon_order_id"))
            != str(receipt.retained_order_id)
        ):
            raise GamingBillingRepairRequiredError(
                "The retained add-on Void receipt does not match its canonical request."
            )
    else:
        raise GamingBillingRepairRequiredError("The Void receipt mode is not supported.")
    return receipt


async def _assert_participant_void_extension_chain(session, gs: GamingSession, settlement: GamingParticipantSettlement) -> None:
    """A Void must not legitimise a corrupt base/amendment/extension projection."""
    expected_timer = _effective_base_duration_minutes(gs)
    expected_amount = _effective_base_price_minor(gs) + extra_controller_surcharge_minor(
        extra_controllers=int(gs.extra_controllers or 0), duration_minutes=expected_timer,
    )
    extensions = list((await session.execute(select(GamingSessionExtension).where(
        GamingSessionExtension.company_id == gs.company_id,
        GamingSessionExtension.gaming_session_id == gs.id,
    ).order_by(GamingSessionExtension.created_at, GamingSessionExtension.id))).scalars().all())
    for extension in extensions:
        if (
            int(extension.billing_revision) != _billing_revision(gs)
            or int(extension.timer_before_minutes) != expected_timer
            or int(extension.amount_before_minor) != expected_amount
            or int(extension.timer_after_minutes) != expected_timer + int(extension.duration_minutes)
            or int(extension.amount_after_minor) != expected_amount + int(extension.total_minor)
            or int(extension.total_minor) != int(extension.package_price_minor) + int(extension.controller_surcharge_minor)
        ):
            raise GamingBillingRepairRequiredError("The participant Void extension chain is inconsistent.")
        expected_timer, expected_amount = int(extension.timer_after_minutes), int(extension.amount_after_minor)
    if gs.timer_minutes != expected_timer or int(settlement.base_amount_minor) != expected_amount:
        raise GamingBillingRepairRequiredError("The participant Void base amount or timer is inconsistent.")


async def _assert_participant_settlement_consistent(session, gs: GamingSession) -> None:
    revision = int(getattr(gs, "participant_revision", 0) or 0)
    if revision == 0:
        if await _has_participant_evidence(session, gs):
            raise GamingBillingRepairRequiredError(
                "Participant revision is missing despite saved attendance or settlement evidence. "
                "POS, Stop, cancellation, and repair are blocked."
            )
        return
    rows = await _participant_rows(session, gs, lock=False)
    settlement = (
        await session.execute(select(GamingParticipantSettlement).where(
            GamingParticipantSettlement.company_id == gs.company_id,
            GamingParticipantSettlement.gaming_session_id == gs.id,
        ))
    ).scalar_one_or_none()
    if settlement is None:
        raise GamingBillingRepairRequiredError("Participant settlement receipt is missing. POS and repair are blocked.")
    lines = list((await session.execute(select(GamingParticipantSettlementLine).where(
        GamingParticipantSettlementLine.company_id == gs.company_id,
        GamingParticipantSettlementLine.settlement_id == settlement.id,
    ))).scalars().all())
    totals = _participant_totals(rows)
    extension_total = int((await session.execute(select(
        func.coalesce(func.sum(GamingSessionExtension.total_minor), 0)
    ).where(
        GamingSessionExtension.company_id == gs.company_id,
        GamingSessionExtension.gaming_session_id == gs.id,
    ))).scalar_one())
    expected_base = _effective_base_price_minor(gs) + extra_controller_surcharge_minor(
        extra_controllers=int(gs.extra_controllers or 0),
        duration_minutes=_effective_base_duration_minutes(gs),
    ) + extension_total
    final_meter = play_elapsed_ms(gs, gs.end_at) if gs.end_at is not None else -1
    max_revision = max(
        (int(row.leave_revision or row.join_revision) for row in rows),
        default=0,
    )
    by_identity = {line.participant_identity_id: line for line in lines}
    if set(by_identity) != set(totals):
        raise GamingBillingRepairRequiredError("Participant settlement lines do not match presence evidence.")
    expected_charge = 0
    for identity_id, (elapsed_ms, interval_count, customer_id) in totals.items():
        line = by_identity[identity_id]
        hours = max(1, ceil(elapsed_ms / 3_600_000))
        minutes = ceil(elapsed_ms / 60_000) if elapsed_ms else 0
        if (
            int(line.play_elapsed_ms) != elapsed_ms
            or line.customer_id != customer_id
            or int(line.played_minutes) != minutes
            or int(line.started_hours) != hours
            or int(line.charge_minor) != hours * 3000
            or int(line.interval_count) != interval_count
        ):
            raise GamingBillingRepairRequiredError("Participant settlement calculation is inconsistent.")
        expected_charge += hours * 3000
    projected_amount = gs.amount_minor
    if gs.status == "cancelled":
        relational_receipt = await _validated_relational_void_receipt(session, gs)
        if relational_receipt is not None:
            if (
                relational_receipt.original_amount_minor
                != int(settlement.amount_after_minor)
                or relational_receipt.session_participant_revision
                != int(settlement.participant_revision)
                or relational_receipt.session_billing_revision != _billing_revision(gs)
            ):
                raise GamingBillingRepairRequiredError(
                    "The relational Void receipt does not match the immutable participant settlement."
                )
            projected_amount = relational_receipt.original_amount_minor
        else:
            audit, void_receipt = await _participant_void_receipt(session, gs)
            original = void_receipt.original
            if (
                original.settlement_id != settlement.id
                or original.settlement_amount_minor != int(settlement.amount_after_minor)
                or original.settlement_revision != int(settlement.participant_revision)
                or original.settlement_final_play_elapsed_ms != int(settlement.final_play_elapsed_ms)
                or audit.business_details.get("added_player_interval_count")
                != sum(int(line.interval_count) for line in lines)
            ):
                raise GamingBillingRepairRequiredError(
                    "The Void receipt does not match the immutable participant settlement."
                )
            projected_amount = original.amount_minor
        await _assert_participant_void_extension_chain(session, gs, settlement)
    if (
        any(row.left_at is None for row in rows)
        or any(int(row.left_play_elapsed_ms or 0) > int(settlement.final_play_elapsed_ms) for row in rows)
        or int(settlement.final_play_elapsed_ms) != final_meter
        or settlement.settled_at != gs.end_at
        or max_revision != revision
        or int(settlement.participant_revision) != revision
        or int(settlement.base_amount_minor) != expected_base
        or int(settlement.guest_charge_minor) != expected_charge
        or int(settlement.amount_after_minor) != int(settlement.base_amount_minor) + expected_charge
        or projected_amount is None
        or int(projected_amount) != int(settlement.amount_after_minor)
    ):
        raise GamingBillingRepairRequiredError("Participant settlement total is inconsistent. POS and repair are blocked.")


async def _has_participant_evidence(session, gs: GamingSession) -> bool:
    participant_exists = exists().where(
        GamingSessionParticipant.company_id == gs.company_id,
        GamingSessionParticipant.gaming_session_id == gs.id,
    )
    settlement_exists = exists().where(
        GamingParticipantSettlement.company_id == gs.company_id,
        GamingParticipantSettlement.gaming_session_id == gs.id,
    )
    return bool((await session.execute(select(or_(participant_exists, settlement_exists)))).scalar_one())


async def _settle_participants(
    session,
    *,
    gs: GamingSession,
    rows: list[GamingSessionParticipant],
    stopped_at: datetime,
    final_meter: int,
    actor_id: UUID,
    terminal_id: UUID,
    stop_key: str,
    stop_hash: str,
    leave_timing_source: str,
) -> None:
    revision_before = int(gs.participant_revision or 0)
    for row in rows:
        if row.left_at is None:
            gs.participant_revision = int(gs.participant_revision or 0) + 1
            row.left_at = stopped_at
            row.left_play_elapsed_ms = final_meter
            row.leave_timing_source = leave_timing_source
            row.left_by = actor_id
            row.left_terminal_id = terminal_id
            row.leave_revision = gs.participant_revision
            row.leave_idempotency_key = f"stop:{row.id}:{stop_hash}"
            row.leave_request_hash = stop_hash
            row.leave_response = {
                "session_id": str(gs.id),
                "participant_id": str(row.id),
                "closed_by_stop": True,
                "participant_revision": int(gs.participant_revision),
            }
    totals = _participant_totals(rows)
    settlement_id = uuid4()
    base_amount = int(gs.amount_minor or 0)
    charge = 0
    for identity_id, (elapsed_ms, interval_count, customer_id) in totals.items():
        hours = max(1, ceil(elapsed_ms / 3_600_000))
        line_charge = hours * 3000
        charge += line_charge
        session.add(GamingParticipantSettlementLine(
            id=uuid4(), company_id=gs.company_id, settlement_id=settlement_id,
            gaming_session_id=gs.id, participant_identity_id=identity_id,
            customer_id=customer_id,
            play_elapsed_ms=elapsed_ms,
            played_minutes=(ceil(elapsed_ms / 60_000) if elapsed_ms else 0),
            started_hours=hours, charge_minor=line_charge, interval_count=interval_count,
        ))
    amount_after = base_amount + charge
    session.add(GamingParticipantSettlement(
        id=settlement_id, company_id=gs.company_id, gaming_session_id=gs.id,
        base_amount_minor=base_amount, guest_charge_minor=charge,
        amount_after_minor=amount_after, final_play_elapsed_ms=final_meter,
        participant_revision_before=revision_before,
        participant_revision=int(gs.participant_revision), settled_at=stopped_at,
        settled_by=actor_id, terminal_id=terminal_id,
        stop_idempotency_key=stop_key, stop_request_hash=stop_hash,
    ))
    gs.amount_minor = amount_after
    session.add(AuditLog(
        actor_user_id=actor_id, company_id=gs.company_id,
        action="gaming_participants_settled", entity_type="GamingSession",
        entity_id=str(gs.id),
        before={"amount_minor": base_amount, "participant_revision": revision_before},
        after={"amount_minor": amount_after, "guest_charge_minor": charge, "participant_revision": int(gs.participant_revision)},
        terminal_id=terminal_id,
    ))


_STOP_REPLAY_IMMUTABLE_FIELDS = (
    "id",
    "station_id",
    "shift_id",
    "status",
    "start_at",
    "end_at",
    "timer_minutes",
    "paused_minutes",
    "paused_at",
    "paused_duration_ms",
    "pause_version",
    "last_pause_transition_at",
    "billable_minutes",
    "amount_minor",
    "rate_per_hour_minor",
    "billing_mode",
    "package_price_minor_snapshot",
    "package_duration_minutes_snapshot",
    "package_variant_snapshot",
    "package_station_type_snapshot",
    "package_pricing_tier_snapshot",
    "extra_controllers",
    "participant_revision",
    "billing_revision",
    "effective_package_price_minor",
    "effective_package_duration_minutes",
    "effective_package_variant",
    "effective_package_station_type",
    "effective_package_pricing_tier",
)


def _stop_replay_matches_current(stored: SessionRead, current: SessionRead) -> bool:
    """Compare persisted Stop and billing evidence, excluding mutable display data."""
    return all(
        getattr(stored, field) == getattr(current, field)
        for field in _STOP_REPLAY_IMMUTABLE_FIELDS
    )


async def _apply_locked_session_stop(
    session,
    *,
    gs: GamingSession,
    participant_rows: list[GamingSessionParticipant],
    participant_revision: int,
    stopped_at: datetime,
    actor_id: UUID,
    terminal_id: UUID,
    operation_id: str | None,
    request_hash: str | None,
    timing_source: Literal["server", "offline_capture"],
) -> None:
    """Apply the financial Stop transition to an already locked session.

    Both the public Stop endpoint and an atomic active/paused Void use this
    single mutation path.  Callers remain responsible for scope, revision and
    participant-event ordering checks before entering it.
    """
    package_billing = is_package_billed(gs)
    if package_billing:
        if has_partial_package_snapshot(gs):
            _require_complete_package_billing_snapshot(gs, operation="stopped")
        if gs.amount_minor is None:
            raise GamingBillingRepairRequiredError(
                "This package session is missing its locked billed amount. Nothing was "
                "stopped. A protected owner must review and repair billing first."
            )
    last_transition = getattr(gs, "last_pause_transition_at", None)
    if last_transition is not None and stopped_at < last_transition:
        raise ConflictError(
            "This stop was captured before a later pause or resume on another screen. "
            "Your session is still saved. Refresh Gaming and review its current timing before stopping.",
            details={
                "issue": "stop_predates_pause_transition",
                "next_action": "Refresh Gaming and review the current session before retrying Stop.",
            },
        )
    participant_final_meter = play_elapsed_ms(gs, stopped_at)
    gs.end_at = stopped_at
    finish_pause(gs, stopped_at)
    gs.billable_minutes = billable_whole_minutes(gs, stopped_at)
    if not package_billing:
        gs.amount_minor = session_amount_minor(gs.billable_minutes, gs.rate_per_hour_minor)
    if participant_revision > 0:
        if operation_id is None or request_hash is None:
            raise ConflictError("Participant billing requires a durable idempotent Stop action.")
        _require_monotonic_participant_meter(participant_rows, participant_final_meter)
        await _settle_participants(
            session,
            gs=gs,
            rows=participant_rows,
            stopped_at=stopped_at,
            final_meter=participant_final_meter,
            actor_id=actor_id,
            terminal_id=terminal_id,
            stop_key=operation_id,
            stop_hash=request_hash,
            leave_timing_source=timing_source,
        )
    gs.status = "ended"
    gs.stopped_by = actor_id
    record_operation(
        session,
        company_id=gs.company_id,
        actor_user_id=actor_id,
        terminal_id=terminal_id,
        action="gaming_session_stopped",
        entity_type="GamingSession",
        entity_id=gs.id,
        operation_id=operation_id,
        after={
            "station_id": str(gs.station_id),
            "shift_id": str(gs.shift_id),
            "end_at": gs.end_at.isoformat(),
            "amount_minor": gs.amount_minor,
            "billable_minutes": gs.billable_minutes,
            "status": gs.status,
        },
    )


@router.post("/sessions/{session_id}/stop", response_model=SessionRead)
async def stop_session(
    session_id: UUID,
    session: SessionDep,
    request: Request,
    payload: SessionStop | None = None,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionRead:
    idempotency_key, request_hash = _gaming_idempotency_or_legacy_ios(request)
    existing_response = None
    if idempotency_key is not None:
        assert request_hash is not None
        existing_response = await check_or_reserve(
            session,
            key=idempotency_key,
            request_hash=request_hash,
            user_id=tenant.user_id,
            terminal_id=tenant.terminal_id,
        )

    gs = (
        await session.execute(
            select(GamingSession).where(GamingSession.id == session_id).with_for_update()
        )
    ).scalar_one_or_none()
    if not gs or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if not station or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    shift = (
        await session.execute(select(Shift).where(Shift.id == gs.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_operational_shift_scope(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="stopping a gaming session",
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )
    server_now = datetime.now(timezone.utc)
    has_captured_end = payload is not None and payload.ended_at is not None
    captured_end = (
        _validated_offline_session_end(
            request=request,
            ended_at=payload.ended_at,
            started_at=gs.start_at,
            server_now=server_now,
        )
        if has_captured_end
        else server_now
    )
    _require_expected_billing_revision(
        gs,
        payload.expected_billing_revision if payload is not None else None,
        operation="Stop",
    )
    amendment = await _assert_package_amendment_consistent(session, gs, lock=True)
    if amendment is not None and captured_end <= amendment.occurred_at:
        raise ConflictError(
            "Stop was captured before the package amendment. Upload session actions in order."
        )
    participant_rows = await _participant_rows(session, gs, lock=True)
    participant_revision = int(getattr(gs, "participant_revision", 0) or 0)
    settlement = (
        await session.execute(select(GamingParticipantSettlement).where(
            GamingParticipantSettlement.company_id == tenant.company_id,
            GamingParticipantSettlement.gaming_session_id == gs.id,
        ))
    ).scalar_one_or_none()
    if participant_revision == 0 and (participant_rows or settlement is not None):
        raise GamingBillingRepairRequiredError(
            "Participant revision is missing despite saved attendance or settlement evidence. "
            "Stop is blocked for protected review."
        )
    if participant_revision > 0:
        expected_revision = payload.expected_participant_revision if payload is not None else None
        required_revision = (
            int(settlement.participant_revision_before)
            if gs.status == "ended" and settlement is not None
            else participant_revision
        )
        if expected_revision is None:
            raise ConflictError(
                "Stop requires the current participant revision. Upload all Join/Leave actions in order, refresh, and retry."
            )
        if expected_revision != required_revision:
            raise ConflictError(
                "Participant list changed or an offline roster action is still pending. Stop was not settled."
            )
        if gs.status == "ended" and settlement is not None and (
            idempotency_key != settlement.stop_idempotency_key
            or request_hash != settlement.stop_request_hash
            or tenant.user_id != settlement.settled_by
            or tenant.terminal_id != settlement.terminal_id
        ):
            raise ConflictError("This session was already stopped by a different durable action. Refresh Gaming.")
        if gs.status != "ended":
            latest_event_at = max(
                (row.left_at or row.joined_at for row in participant_rows),
                default=gs.start_at,
            )
            if captured_end <= latest_event_at:
                raise ConflictError(
                    "Stop time must follow the latest participant action. Upload the session outbox in order."
                )
    if gs.status == "ended":
        # Response-loss retry: validate the exact operational scope first,
        # then return the already-computed result.
        # The original shift may have been closed after the successful stop.
        if has_captured_end and (
            gs.end_at is None or abs((gs.end_at - captured_end).total_seconds()) > 1
        ):
            raise ConflictError("Session was already stopped at a different time. Refresh Gaming.")
        await _assert_participant_settlement_consistent(session, gs)
        response = session_read(gs)
        if existing_response is not None and not _stop_replay_matches_current(
            SessionRead.model_validate(existing_response["body"]),
            response,
        ):
            raise GamingBillingRepairRequiredError("Stored Stop replay does not match the immutable participant settlement.")
        if idempotency_key is not None:
            await store_response(
                session,
                key=idempotency_key,
                status_code=status.HTTP_200_OK,
                body=response.model_dump(mode="json"),
            )
        return response
    if gs.status == "cancelled":
        raise BusinessRuleError("session was cancelled")
    if gs.status not in ("active", "paused"):
        raise BusinessRuleError(f"cannot stop a session in status={gs.status}")
    if shift.status != "open":
        raise BusinessRuleError(
            "Shift is "
            f"{shift.status}. Open a shift for this terminal before stopping a gaming session."
        )
    if gs.status == "paused" and getattr(gs, "paused_at", None) is None:
        raise GamingBillingRepairRequiredError(
            "This legacy paused session has no recorded pause start, so its play "
            "duration and charge cannot be calculated safely. Nothing was stopped "
            "or billed. If play never began, void it with a reason; otherwise ask "
            "the protected owner to reconcile the session before billing.",
            details={
                "issue": "legacy_pause_time_unknown",
                "next_action": (
                    "If play never began, void the session with a reason. Otherwise "
                    "ask the protected owner to reconcile its timing before billing."
                ),
            },
        )
    await _apply_locked_session_stop(
        session,
        gs=gs,
        participant_rows=participant_rows,
        participant_revision=participant_revision,
        stopped_at=captured_end,
        actor_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
        operation_id=idempotency_key,
        request_hash=request_hash,
        timing_source=("offline_capture" if has_captured_end else "server"),
    )
    response = session_read(gs)
    if idempotency_key is not None:
        await store_response(
            session,
            key=idempotency_key,
            status_code=status.HTTP_200_OK,
            body=response.model_dump(mode="json"),
        )
    return response


async def _addon_receipt_for_key(
    session,
    *,
    company_id: UUID,
    idempotency_key: str,
) -> GamingSessionAddon | None:
    """Find a durable add or void receipt after generic-key retention expires."""
    return (
        await session.execute(
            select(GamingSessionAddon)
            .where(
                GamingSessionAddon.company_id == company_id,
                or_(
                    GamingSessionAddon.idempotency_key == idempotency_key,
                    GamingSessionAddon.void_idempotency_key == idempotency_key,
                ),
            )
            .with_for_update()
        )
    ).scalar_one_or_none()


async def _lock_session_addon_catalog(
    session,
    *,
    company_id: UUID,
    payload: SessionAddonCreate,
) -> MenuItem:
    """Lock every mutable catalog row used by one immutable price snapshot."""
    item = (
        await session.execute(
            select(MenuItem)
            .where(
                MenuItem.id == payload.menu_item_id,
                MenuItem.company_id == company_id,
                MenuItem.deleted_at.is_(None),
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if item is None:
        raise NotFoundError("menu item not found")
    if not item.is_available:
        raise BusinessRuleError("menu item is not available")
    if item.type not in {"food", "drink", "dessert"}:
        raise BusinessRuleError(
            "Only food, drink, or dessert catalog items may be added to a Gaming session."
        )

    if payload.variant_id is not None:
        # The pricing service performs the semantic item/active checks. This
        # lock prevents a concurrent catalog edit between validation and the
        # immutable snapshot insert.
        await session.execute(
            select(MenuVariant)
            .where(
                MenuVariant.company_id == company_id,
                MenuVariant.id == payload.variant_id,
            )
            .with_for_update()
        )
    await session.execute(
        select(MenuModifierGroup)
        .where(
            MenuModifierGroup.company_id == company_id,
            MenuModifierGroup.menu_item_id == payload.menu_item_id,
        )
        .order_by(MenuModifierGroup.id)
        .with_for_update()
    )
    modifier_ids = sorted(
        {selection.modifier_id for selection in payload.modifiers},
        key=str,
    )
    if modifier_ids:
        await session.execute(
            select(MenuModifier)
            .where(
                MenuModifier.company_id == company_id,
                MenuModifier.id.in_(modifier_ids),
            )
            .order_by(MenuModifier.id)
            .with_for_update()
        )
    return item


@router.get(
    "/sessions/{session_id}/addons",
    response_model=list[SessionAddonRead],
)
async def list_session_addons(
    session_id: UUID,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.read")),
) -> list[SessionAddonRead]:
    """Return active and voided staged items so clients can recover after restart."""
    gs = (
        await session.execute(
            select(GamingSession).where(
                GamingSession.id == session_id,
                GamingSession.company_id == tenant.company_id,
            )
        )
    ).scalar_one_or_none()
    if gs is None:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if station is None or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    if tenant.branch_id is None or station.branch_id != tenant.branch_id:
        raise NotFoundError("session not found")

    addons = (
        await session.execute(
            select(GamingSessionAddon)
            .where(
                GamingSessionAddon.company_id == tenant.company_id,
                GamingSessionAddon.gaming_session_id == gs.id,
            )
            .order_by(GamingSessionAddon.created_at, GamingSessionAddon.id)
        )
    ).scalars().all()
    return [session_addon_read(addon) for addon in addons]


@router.post(
    "/sessions/{session_id}/addons",
    response_model=SessionAddonRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_session_addon(
    session_id: UUID,
    payload: SessionAddonCreate,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionAddonRead:
    """Stage one server-priced snack/drink without moving stock yet."""
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return SessionAddonRead.model_validate(existing_response["body"])
    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required for Gaming add-ons")
    if tenant.branch_id is None:
        raise BusinessRuleError("token has no branch_id")

    durable_receipt = await _addon_receipt_for_key(
        session,
        company_id=tenant.company_id,
        idempotency_key=idempotency_key,
    )
    if durable_receipt is not None:
        if (
            durable_receipt.idempotency_key != idempotency_key
            or durable_receipt.request_hash != request_hash
            or durable_receipt.gaming_session_id != session_id
            or durable_receipt.created_by != tenant.user_id
            or durable_receipt.created_terminal_id != tenant.terminal_id
        ):
            raise ConflictError(
                "Idempotency-Key already belongs to a different Gaming add-on action."
            )
        response = session_addon_read(durable_receipt)
        await store_response(
            session,
            key=idempotency_key,
            status_code=status.HTTP_201_CREATED,
            body=response.model_dump(mode="json"),
        )
        return response

    gs = (
        await session.execute(
            select(GamingSession)
            .where(
                GamingSession.id == session_id,
                GamingSession.company_id == tenant.company_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if gs is None:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if station is None or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    if station.branch_id != tenant.branch_id:
        raise NotFoundError("session not found")
    if gs.order_id is not None:
        raise BusinessRuleError("This session was already sent to POS.")
    if gs.status not in {"active", "paused"}:
        raise BusinessRuleError(
            "New Gaming add-ons require an active or paused session."
        )
    await _require_terminal_purpose(
        session,
        tenant=tenant,
        allowed=_GAMING_SOURCE_TERMINAL_PURPOSES,
        invalid_message=(
            "This terminal is not configured to host Gaming sessions. "
            "Select the Gaming Area terminal."
        ),
    )
    shift = (
        await session.execute(
            select(Shift).where(Shift.id == gs.shift_id).with_for_update()
        )
    ).scalar_one_or_none()
    require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="adding an item to this Gaming session",
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )

    duplicate_line = (
        await session.execute(
            select(GamingSessionAddon.id).where(
                GamingSessionAddon.gaming_session_id == gs.id,
                GamingSessionAddon.client_line_id == payload.client_line_id,
            )
        )
    ).scalar_one_or_none()
    if duplicate_line is not None:
        raise ConflictError(
            "client_line_id already belongs to another saved item on this session.",
            details={"addon_id": str(duplicate_line)},
        )

    item = await _lock_session_addon_catalog(
        session,
        company_id=tenant.company_id,
        payload=payload,
    )
    priced_order = await OrderPricingService(session).price_order(
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        line_requests=[
            LineRequest(
                menu_item_id=payload.menu_item_id,
                qty=payload.qty,
                variant_id=payload.variant_id,
                modifiers=tuple(
                    ModifierSelection(
                        modifier_id=selection.modifier_id,
                        quantity=selection.qty,
                    )
                    for selection in payload.modifiers
                ),
            )
        ],
        customer_id=getattr(gs, "customer_id", None),
        customer_phone=gs.customer_phone,
    )
    priced_line = priced_order.lines[0]
    catalog_unit_price_minor = int(
        priced_line.base_unit_price_minor
        + priced_line.customization_unit_delta_minor
    )
    if catalog_unit_price_minor != payload.expected_unit_price_minor:
        raise ConflictError(
            "Menu pricing changed after this item was selected. Refresh Gaming and try again.",
            details={
                "expected_unit_price_minor": payload.expected_unit_price_minor,
                "current_unit_price_minor": catalog_unit_price_minor,
            },
        )

    addon = GamingSessionAddon(
        id=uuid4(),
        company_id=tenant.company_id,
        gaming_session_id=gs.id,
        client_line_id=payload.client_line_id,
        menu_item_id=item.id,
        menu_item_name_snapshot=priced_line.name,
        menu_item_type_snapshot=priced_line.item_type,
        variant_id=(
            priced_line.variant_snapshot.id
            if priced_line.variant_snapshot is not None
            else None
        ),
        variant_snapshot=(
            priced_line.variant_snapshot.as_dict()
            if priced_line.variant_snapshot is not None
            else None
        ),
        modifiers=[snapshot.as_dict() for snapshot in priced_line.modifier_snapshots],
        qty=priced_line.qty,
        catalog_unit_price_minor=catalog_unit_price_minor,
        unit_price_minor=priced_line.unit_inclusive_minor,
        line_total_minor=priced_line.line_inclusive_minor,
        discount_minor=priced_line.discount_minor,
        hsn_or_sac=priced_line.hsn_or_sac or None,
        tax_rate=priced_line.tax_rate,
        taxable_value_minor=priced_line.taxable_value_minor,
        cgst_minor=priced_line.cgst_minor,
        sgst_minor=priced_line.sgst_minor,
        igst_minor=priced_line.igst_minor,
        cess_minor=priced_line.cess_minor,
        note=payload.note,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        created_by=tenant.user_id,
        created_terminal_id=tenant.terminal_id,
    )
    session.add(addon)
    session.add(
        AuditLog(
            actor_user_id=tenant.user_id,
            company_id=tenant.company_id,
            action="gaming_session_addon_added",
            entity_type="GamingSessionAddon",
            entity_id=str(addon.id),
            before=None,
            after={
                "gaming_session_id": str(gs.id),
                "client_line_id": str(payload.client_line_id),
                "menu_item_id": str(item.id),
                "menu_item_name": priced_line.name,
                "menu_item_type": priced_line.item_type,
                "qty": priced_line.qty,
                "line_total_minor": priced_line.line_inclusive_minor,
                "idempotency_key": idempotency_key,
            },
            terminal_id=tenant.terminal_id,
            reason="Item consumed during Gaming session; staged for combined POS bill",
        )
    )
    await session.flush()
    response = session_addon_read(addon)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/sessions/{session_id}/addons/{addon_id}/void",
    response_model=SessionAddonRead,
)
async def void_session_addon(
    session_id: UUID,
    addon_id: UUID,
    payload: SessionAddonVoid,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionAddonRead:
    """Reason-soft-void one staged item before POS handoff."""
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return SessionAddonRead.model_validate(existing_response["body"])
    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required for Gaming add-on voids")
    if tenant.branch_id is None:
        raise BusinessRuleError("token has no branch_id")

    durable_receipt = await _addon_receipt_for_key(
        session,
        company_id=tenant.company_id,
        idempotency_key=idempotency_key,
    )
    if durable_receipt is not None:
        if (
            durable_receipt.id != addon_id
            or durable_receipt.gaming_session_id != session_id
            or durable_receipt.void_idempotency_key != idempotency_key
            or durable_receipt.void_request_hash != request_hash
            or durable_receipt.voided_by != tenant.user_id
            or durable_receipt.voided_terminal_id != tenant.terminal_id
        ):
            raise ConflictError(
                "Idempotency-Key already belongs to a different Gaming add-on action."
            )
        response = session_addon_read(durable_receipt)
        await store_response(
            session,
            key=idempotency_key,
            status_code=status.HTTP_200_OK,
            body=response.model_dump(mode="json"),
        )
        return response

    gs = (
        await session.execute(
            select(GamingSession)
            .where(
                GamingSession.id == session_id,
                GamingSession.company_id == tenant.company_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if gs is None:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if station is None or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    if station.branch_id != tenant.branch_id:
        raise NotFoundError("session not found")
    if gs.order_id is not None:
        raise BusinessRuleError("An item cannot be voided after POS handoff.")
    if gs.status not in {"active", "paused", "ended"}:
        raise BusinessRuleError(
            "A Gaming add-on can only be voided before handoff from an active, "
            "paused, or stopped session."
        )
    await _require_terminal_purpose(
        session,
        tenant=tenant,
        allowed=_GAMING_SOURCE_TERMINAL_PURPOSES,
        invalid_message=(
            "This terminal is not configured to host Gaming sessions. "
            "Select the Gaming Area terminal."
        ),
    )
    shift = (
        await session.execute(
            select(Shift).where(Shift.id == gs.shift_id).with_for_update()
        )
    ).scalar_one_or_none()
    require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="voiding an item on this Gaming session",
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )

    addon = (
        await session.execute(
            select(GamingSessionAddon)
            .where(
                GamingSessionAddon.id == addon_id,
                GamingSessionAddon.company_id == tenant.company_id,
                GamingSessionAddon.gaming_session_id == gs.id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if addon is None:
        raise NotFoundError("Gaming session add-on not found")
    if addon.voided_at is not None:
        raise ConflictError(
            "This Gaming add-on was already voided by another action. Refresh Gaming."
        )

    now = datetime.now(timezone.utc)
    addon.voided_at = now
    addon.voided_by = tenant.user_id
    addon.void_reason = payload.reason
    addon.void_idempotency_key = idempotency_key
    addon.void_request_hash = request_hash
    addon.voided_terminal_id = tenant.terminal_id
    session.add(
        AuditLog(
            actor_user_id=tenant.user_id,
            company_id=tenant.company_id,
            action="gaming_session_addon_voided",
            entity_type="GamingSessionAddon",
            entity_id=str(addon.id),
            before={"voided_at": None},
            after={
                "gaming_session_id": str(gs.id),
                "voided_at": now.isoformat(),
                "void_reason": payload.reason,
                "void_idempotency_key": idempotency_key,
            },
            terminal_id=tenant.terminal_id,
            reason=payload.reason,
        )
    )
    await session.flush()
    response = session_addon_read(addon)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


def _require_void_source_authority(
    shift: Shift | None, *, station: Station, tenant: TenantContext,
) -> Shift:
    """Scoped Gaming authority; linked POS and mutation/replay rules stay at the caller."""
    owner_void = has_owner_role(tenant.roles)
    if shift is None or shift.company_id != tenant.company_id:
        raise NotFoundError("Shift not found for this company.")
    if shift.branch_id != station.branch_id or shift.branch_id != tenant.branch_id:
        raise BusinessRuleError("Shift branch does not match the gaming station branch.")
    if shift.status == "open" or not owner_void:
        shift = require_operational_shift_scope(
            shift,
            company_id=tenant.company_id,
            branch_id=tenant.branch_id,
            terminal_id=tenant.terminal_id,
            operation="voiding a gaming session",
            resource_branch_id=station.branch_id,
            resource_name="gaming station",
        )
    if (
        shift.status == "open"
        and (
            (shift.operator_user_id is None and shift.operator_revision is None)
            or (
                shift.operator_revision is not None
                and shift.operator_revision >= 1
                and shift.operator_user_id == tenant.user_id
            )
        )
    ):
        return shift
    require_shift_opener(
        shift,
        user_id=tenant.user_id,
        protected_access=owner_void,
        operation="void a gaming session on this shift",
    )
    return shift


@router.post("/sessions/{session_id}/cancel", response_model=SessionRead)
async def cancel_session(
    session_id: UUID,
    payload: SessionCancel,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> SessionRead:
    """Void an eligible Gaming session while preserving financial evidence.

    The shift opener or any public Owner may void an unlinked session in the
    exact operational scope. Sessions already handed to POS are refused here;
    their exact unpaid charge requires the dedicated Owner POS review workflow.
    """
    key, request_hash = _require_idempotency(request)
    cached = await check_or_reserve(session, key=key, request_hash=request_hash,
        user_id=tenant.user_id, terminal_id=tenant.terminal_id)
    gs = (
        await session.execute(
            select(GamingSession).where(GamingSession.id == session_id).with_for_update()
        )
    ).scalar_one_or_none()
    if not gs or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if not station or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    owner_void = has_owner_role(tenant.roles)
    linked_order_at_request = gs.order_id is not None
    if payload.expected_order_id != gs.order_id:
        raise ConflictError(
            "The session's POS link changed after review. Refresh Gaming; nothing was voided."
        )
    if linked_order_at_request:
        if not owner_void:
            raise ForbiddenError(
                "Only an Owner can void a gaming charge after it reaches POS."
            )
        raise BusinessRuleError(
            "This session has reached POS. Void its exact unpaid gaming charge from the Owner POS review."
        )

    # Linked review locks Order before Shift before GamingSession. Refuse that
    # path before taking a Shift lock here, so the two workflows cannot form a
    # GS->Shift / Order->Shift->GS cycle.
    shift_ids = {gs.shift_id}
    if payload.retained_target_shift_id is not None:
        shift_ids.add(payload.retained_target_shift_id)
    locked_shifts = (
        await session.execute(
            select(Shift)
            .where(Shift.id.in_(sorted(shift_ids, key=str)))
            .order_by(Shift.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalars().all()
    shifts_by_id = {row.id: row for row in locked_shifts}
    shift = shifts_by_id.get(gs.shift_id)
    shift = _require_void_source_authority(shift, station=station, tenant=tenant)
    has_participant_evidence = (
        int(getattr(gs, "participant_revision", 0) or 0) > 0
        or await _has_participant_evidence(session, gs)
    )
    if gs.status == "cancelled":
        if has_participant_evidence:
            await _assert_participant_settlement_consistent(session, gs)
            await _assert_package_amendment_consistent(session, gs, lock=True)
            audit, receipt = await _participant_void_receipt(session, gs)
            if (
                key is None or key != receipt.idempotency_key or request_hash != receipt.request_hash
                or payload.model_dump(mode="json") != receipt.request.model_dump(mode="json")
                or audit.actor_user_id != tenant.user_id or audit.terminal_id != tenant.terminal_id
            ):
                raise IdempotencyConflict("This session already has a different immutable Void receipt. Refresh to review the recorded result.")
            await store_response(session, key=key, status_code=200, body=receipt.response.model_dump(mode="json"))
            return receipt.response
        audit, original_request, response, original_hash = await _nonparticipant_void_receipt(
            session, gs
        )
        if (
            key != audit.operation_id
            or request_hash != original_hash
            or payload.model_dump(mode="json") != original_request.model_dump(mode="json")
            or audit.actor_user_id != tenant.user_id
            or audit.terminal_id != tenant.terminal_id
        ):
            raise IdempotencyConflict(
                "This session already has a different immutable Void receipt. "
                "Refresh to review the recorded result."
            )
        await store_response(session, key=key, status_code=200, body=response.model_dump(mode="json"))
        return response
    if cached is not None:
        raise ConflictError("A stored Void response does not match this session's current state. Nothing was changed.")
    if gs.status not in ("active", "paused", "ended"):
        raise BusinessRuleError(f"cannot cancel a session in status={gs.status}")
    original_status = gs.status
    stopped_before_void = False
    server_now = datetime.now(timezone.utc)
    void_elapsed_ms = _session_void_elapsed_ms(gs, server_now=server_now)
    reason, user_reason_supplied = _void_reason_policy(
        payload,
        elapsed_ms=void_elapsed_ms,
    )
    active_addons = (
        (
            await session.execute(
                select(GamingSessionAddon)
                .where(
                    GamingSessionAddon.company_id == tenant.company_id,
                    GamingSessionAddon.gaming_session_id == gs.id,
                    GamingSessionAddon.voided_at.is_(None),
                )
                .order_by(GamingSessionAddon.created_at, GamingSessionAddon.id)
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    retained_target_shift: Shift | None = None
    if active_addons:
        await require_permission(session, tenant, "pos.read")
        if payload.retained_target_shift_id is None:
            raise BusinessRuleError(
                "Choose the open POS shift that will retain the consumed add-ons. "
                "Nothing was voided."
            )
        retained_target_shift = shifts_by_id.get(payload.retained_target_shift_id)
        if retained_target_shift is None or retained_target_shift.company_id != tenant.company_id:
            raise NotFoundError("Target POS shift not found for this company.")
        if retained_target_shift.branch_id != station.branch_id:
            raise BusinessRuleError(
                "Target POS shift branch does not match the gaming station branch."
            )
        if retained_target_shift.status != "open":
            raise BusinessRuleError(
                "The selected POS shift is not open. Refresh and choose an open shift."
            )
        target_terminal = await session.get(Terminal, retained_target_shift.terminal_id)
        if (
            target_terminal is None
            or target_terminal.branch_id != retained_target_shift.branch_id
            or getattr(target_terminal, "is_active", True) is False
            or target_terminal.purpose not in _POS_DESTINATION_TERMINAL_PURPOSES
        ):
            raise BusinessRuleError(
                "The selected shift is not an active Cafe POS or Hybrid destination."
            )
    elif payload.retained_target_shift_id is not None:
        raise ConflictError(
            "This session has no consumed add-ons to retain. Refresh Gaming before voiding."
        )
    if gs.status in {"active", "paused"} and not (
        gs.status == "paused" and getattr(gs, "paused_at", None) is None
    ):
        if shift.status != "open":
            raise BusinessRuleError(
                f"Shift is {shift.status}. Only an ended legacy session can be voided after shift close."
            )
        _require_expected_billing_revision(
            gs,
            payload.expected_billing_revision,
            operation="Void",
        )
        amendment = await _assert_package_amendment_consistent(session, gs, lock=True)
        if amendment is not None and server_now <= amendment.occurred_at:
            raise ConflictError(
                "Void was requested before the package amendment. Refresh Gaming and retry."
            )
        participant_rows = await _participant_rows(session, gs, lock=True)
        participant_revision = int(getattr(gs, "participant_revision", 0) or 0)
        settlement_before = (
            await session.execute(
                select(GamingParticipantSettlement).where(
                    GamingParticipantSettlement.company_id == tenant.company_id,
                    GamingParticipantSettlement.gaming_session_id == gs.id,
                )
            )
        ).scalar_one_or_none()
        if participant_revision == 0 and (participant_rows or settlement_before is not None):
            raise GamingBillingRepairRequiredError(
                "Participant revision is missing despite saved attendance evidence. Void is blocked for review."
            )
        if participant_revision > 0:
            if key is None or request_hash is None:
                raise ConflictError(
                    "A session with player attendance requires one durable idempotent Void action."
                )
            if (
                payload.expected_participant_revision is None
                or payload.expected_billing_revision is None
            ):
                raise BusinessRuleError(
                    "Void requires the reviewed participant and billing revisions plus "
                    "an Idempotency-Key. Update the app and refresh Gaming."
                )
            package_billing = is_package_billed(gs)
            if package_billing:
                amount_changed = (
                    payload.expected_amount_minor is None
                    or payload.expected_amount_minor != gs.amount_minor
                )
            else:
                # Hourly billing is intentionally uncomputed until the atomic
                # Stop below. Both reviewed and current values must remain null.
                amount_changed = (
                    payload.expected_amount_minor is not None
                    or gs.amount_minor is not None
                )
            if (
                payload.expected_participant_revision != participant_revision
                or payload.expected_billing_revision != _billing_revision(gs)
                or amount_changed
            ):
                raise ConflictError(
                    "The running session changed after review. Refresh Gaming before voiding."
                )
            latest_event_at = max(
                (row.left_at or row.joined_at for row in participant_rows),
                default=gs.start_at,
            )
            if server_now <= latest_event_at:
                raise ConflictError(
                    "Void time must follow the latest player action. Upload saved actions and retry."
                )
        await _apply_locked_session_stop(
            session,
            gs=gs,
            participant_rows=participant_rows,
            participant_revision=participant_revision,
            stopped_at=server_now,
            actor_id=tenant.user_id,
            terminal_id=tenant.terminal_id,
            operation_id=key,
            request_hash=request_hash,
            timing_source="server",
        )
        # AsyncSession deliberately disables autoflush.  The atomic Void now
        # validates the just-created participant settlement before it mutates
        # the ended projection, so make the staged receipt visible to those
        # read-after-write consistency queries without committing the transaction.
        await session.flush()
        stopped_before_void = True
        has_participant_evidence = participant_revision > 0
    elif gs.status == "paused" and getattr(gs, "paused_at", None) is None:
        # The legacy meter is unknowable. A reason is mandatory and the Void
        # intentionally preserves that fact instead of inventing a Stop bill.
        if not user_reason_supplied:
            raise BusinessRuleError("This legacy paused session requires a void reason.")
        if has_participant_evidence:
            raise GamingBillingRepairRequiredError(
                "Legacy pause timing is unknown and player attendance exists. Protected review is required."
            )
    elif has_participant_evidence:
        await _assert_participant_settlement_consistent(session, gs)
        await _assert_package_amendment_consistent(session, gs, lock=True)
        if key is None or request_hash is None or any(
            value is None
            for value in (
                payload.expected_participant_revision,
                payload.expected_billing_revision,
                payload.expected_amount_minor,
            )
        ):
            raise BusinessRuleError(
                "Void requires the reviewed participant revision, billing revision, amount and Idempotency-Key. Update the app and refresh Gaming."
            )
        if (
            payload.expected_participant_revision != int(gs.participant_revision or 0)
            or payload.expected_billing_revision != _billing_revision(gs)
            or payload.expected_amount_minor != gs.amount_minor
        ):
            raise ConflictError("The stopped session changed after review. Refresh and review Void again.")
    if gs.status == "ended":
        _require_repaired_ended_amount(gs)
    if shift.status != "open" and not owner_void:
        raise BusinessRuleError(
            f"Shift is {shift.status}. Ask an Owner to void this legacy ended session."
        )
    if shift.status != "open" and gs.status != "ended":
        raise BusinessRuleError(
            "An Owner may only void a legacy ended session after its shift closed."
        )
    settlement = None
    original = None
    if has_participant_evidence:
        await _assert_participant_settlement_consistent(session, gs)
        await _assert_package_amendment_consistent(session, gs, lock=True)
        settlement = (await session.execute(select(GamingParticipantSettlement).where(
            GamingParticipantSettlement.company_id == gs.company_id,
            GamingParticipantSettlement.gaming_session_id == gs.id,
        ))).scalar_one()
        await _assert_participant_void_extension_chain(session, gs, settlement)
        if gs.end_at is None or gs.billable_minutes != billable_whole_minutes(gs, gs.end_at):
            raise GamingBillingRepairRequiredError("The stopped session's played minutes are inconsistent. Void was not applied.")
        original = ParticipantVoidOriginal(
            station_id=gs.station_id, shift_id=gs.shift_id,
            amount_minor=gs.amount_minor, billable_minutes=gs.billable_minutes,
            timer_minutes=gs.timer_minutes, start_at=gs.start_at, end_at=gs.end_at,
            participant_revision=int(gs.participant_revision), billing_revision=_billing_revision(gs),
            settlement_id=settlement.id, settlement_amount_minor=int(settlement.amount_after_minor),
            settlement_revision=int(settlement.participant_revision),
            settlement_final_play_elapsed_ms=int(settlement.final_play_elapsed_ms),
        )
    retained_order: Order | None = None
    retained_mappings: list[tuple[GamingSessionAddon, OrderLine]] = []
    if active_addons:
        if retained_target_shift is None:  # defensive; validated above
            raise BusinessRuleError("A reviewed POS target is required for retained add-ons.")
        retained_order, retained_mappings = await create_retained_addon_order(
            session,
            gaming_session=gs,
            target_shift=retained_target_shift,
            addons=active_addons,
            actor_user_id=tenant.user_id,
            at=server_now,
        )

    voided_amount_minor = int(gs.amount_minor or 0)
    voided_billable_minutes = int(gs.billable_minutes or 0)
    finish_pause(gs, server_now)
    gs.status = "cancelled"
    gs.end_at = gs.end_at or server_now
    gs.billable_minutes = 0
    gs.amount_minor = 0
    gs.cancelled_at = server_now
    gs.cancelled_by = tenant.user_id
    gs.cancel_reason = reason
    response = session_read(gs)
    relational_receipt_id = uuid4() if active_addons else None
    if original is not None:
        receipt_id = relational_receipt_id or uuid4()
        response = response.model_copy(update={
            "cancellation_receipt_id": receipt_id,
            "cancellation_idempotency_key": key,
            "cancellation_request_hash": request_hash,
        })
        receipt = ParticipantVoidReceipt(version=1, receipt_id=receipt_id,
            idempotency_key=key, request_hash=request_hash, request=payload,
            original=original, response=response)
        audit = record_operation(session, company_id=tenant.company_id, actor_user_id=tenant.user_id,
            terminal_id=tenant.terminal_id, action="gaming_session_voided",
            entity_type="GamingSession", entity_id=gs.id, operation_id=key,
            before={"status": "ended", **original.model_dump(mode="json")},
            after=receipt.model_dump(mode="json"), reason=reason)
        audit.created_at = server_now
        audit.business_details = {
            "voided_amount_minor": original.amount_minor,
            "amount_after_void_minor": 0,
            "original_billable_minutes": original.billable_minutes,
            "added_player_interval_count": sum(
                int(line.interval_count) for line in (await session.execute(
                    select(GamingParticipantSettlementLine).where(
                        GamingParticipantSettlementLine.company_id == gs.company_id,
                        GamingParticipantSettlementLine.settlement_id == settlement.id,
                    )
                )).scalars().all()
            ),
            "attendance_retained": True,
            "status": "cancelled",
            "reason": reason,
            "user_reason_supplied": user_reason_supplied,
            "server_play_elapsed_ms": void_elapsed_ms,
            "reason_required_after_ms": _VOID_REASON_REQUIRED_AFTER_MS,
            "linked_pos_order_retained": gs.order_id is not None,
            "retained_addon_count": len(active_addons),
            "pre_stop_status": original_status,
            "idempotency_key": key,
            "request_hash": request_hash,
            "request": payload.model_dump(mode="json"),
        }
    else:
        receipt_id = relational_receipt_id or uuid4()
        response = response.model_copy(update={
            "cancellation_receipt_id": receipt_id,
            "cancellation_idempotency_key": key,
            "cancellation_request_hash": request_hash,
        })
        audit = record_operation(
            session,
            company_id=tenant.company_id,
            actor_user_id=tenant.user_id,
            terminal_id=tenant.terminal_id,
            action="gaming_session_voided",
            entity_type="GamingSession",
            entity_id=gs.id,
            operation_id=key,
            before={
                "status": "ended" if stopped_before_void else original_status,
                "amount_minor": voided_amount_minor,
                "billable_minutes": voided_billable_minutes,
                "order_id": str(gs.order_id) if gs.order_id is not None else None,
            },
            after=response.model_dump(mode="json"),
            reason=reason,
        )
        audit.created_at = server_now
        audit.business_details = {
            "voided_amount_minor": voided_amount_minor,
            "amount_after_void_minor": 0,
            "original_billable_minutes": voided_billable_minutes,
            "attendance_retained": False,
            "status": "cancelled",
            "reason": reason,
            "user_reason_supplied": user_reason_supplied,
            "server_play_elapsed_ms": void_elapsed_ms,
            "reason_required_after_ms": _VOID_REASON_REQUIRED_AFTER_MS,
            "linked_pos_order_retained": gs.order_id is not None,
            "retained_addon_count": len(active_addons),
            "pre_stop_status": original_status,
            "idempotency_key": key,
            "request_hash": request_hash,
            "request": payload.model_dump(mode="json"),
        }
    if retained_order is not None:
        if relational_receipt_id is None:
            raise RuntimeError("retained add-on bill requires a receipt id")
        relational_receipt = GamingVoidReceipt(
            id=relational_receipt_id,
            company_id=tenant.company_id,
            gaming_session_id=gs.id,
            source_order_id=None,
            retained_order_id=retained_order.id,
            gaming_charge_line_id=None,
            actor_user_id=tenant.user_id,
            terminal_id=tenant.terminal_id,
            mode="unlinked_addons",
            original_session_status=original_status,
            original_amount_minor=voided_amount_minor,
            session_billing_revision=_billing_revision(gs),
            session_participant_revision=int(gs.participant_revision or 0),
            source_order_status=None,
            source_checkout_version=None,
            source_total_minor=None,
            retained_total_minor=int(retained_order.total_minor),
            addon_count=len(active_addons),
            reason=reason,
            idempotency_key=key,
            request_hash=request_hash,
            request_payload=payload.model_dump(mode="json"),
            response_payload=response.model_dump(mode="json"),
            voided_at=server_now,
        )
        session.add(relational_receipt)
        await session.flush([relational_receipt])
        for addon, line in retained_mappings:
            session.add(
                GamingVoidAddonLine(
                    id=uuid4(),
                    receipt_id=relational_receipt_id,
                    addon_id=addon.id,
                    order_line_id=line.id,
                    source_order_id=None,
                    retained_order_id=retained_order.id,
                )
            )
    await session.flush()
    await store_response(session, key=key, status_code=200, body=response.model_dump(mode="json"))
    return response


@router.post("/sessions/{session_id}/resolve-legacy-pause", response_model=SessionRead)
async def resolve_legacy_paused_session(
    session_id: UUID,
    payload: LegacyPausedSessionResolution,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("admin.audit.read")),
) -> SessionRead:
    """End one pre-0068 paused row without fabricating its unknown pause start.

    This is intentionally not a normal Stop operation.  The protected owner
    supplies the reviewed final time, billable minutes, and amount; the server
    only accepts a still-unresolved legacy shape and preserves the known legacy
    pause duration unchanged.  The chosen facts and confirmation are retained
    in an explicit append-only audit record.
    """
    if not tenant.audit_access:
        raise ForbiddenError(
            "Only the protected owner can resolve a legacy paused session."
        )
    if tenant.branch_id is None:
        raise BusinessRuleError(
            "Select the session's branch before resolving its legacy pause."
        )

    # Authenticate branch scope before consulting the generic replay cache.
    # Otherwise the same owner and headerless idempotency key could replay a
    # response after switching to another branch.
    scoped_session_id = (
        await session.execute(
            select(GamingSession.id)
            .join(Station, Station.id == GamingSession.station_id)
            .where(
                GamingSession.id == session_id,
                GamingSession.company_id == tenant.company_id,
                Station.company_id == tenant.company_id,
                Station.branch_id == tenant.branch_id,
            )
        )
    ).scalar_one_or_none()
    if scoped_session_id is None:
        raise NotFoundError("session not found")

    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return SessionRead.model_validate(existing_response["body"])

    gs = (
        await session.execute(
            select(GamingSession)
            .where(
                GamingSession.id == session_id,
                GamingSession.company_id == tenant.company_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()
    if gs is None:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if (
        station is None
        or station.company_id != tenant.company_id
        or station.branch_id != tenant.branch_id
    ):
        raise NotFoundError("session not found")
    amendment = await _assert_package_amendment_consistent(session, gs, lock=True)
    if amendment is not None:
        raise BusinessRuleError(
            "An amended package session cannot use legacy pause resolution. "
            "Review its immutable amendment receipt instead."
        )

    if gs.order_id is not None:
        raise ConflictError(
            "This session already has a POS order and cannot use legacy pause "
            "resolution. Review the existing bill instead."
        )
    if gs.status != "paused":
        raise ConflictError(
            "This session is no longer an unresolved legacy pause. Refresh Gaming "
            "and review its current state."
        )
    if gs.paused_at is not None:
        raise ConflictError(
            "This session has an authoritative pause start. Resume or stop it through "
            "the normal Gaming controls."
        )
    if (
        int(gs.pause_version or 0) != 0
        or gs.last_pause_transition_at is not None
        or gs.end_at is not None
        or gs.billable_minutes is not None
        or gs.cancelled_at is not None
        or gs.cancelled_by is not None
        or gs.cancel_reason is not None
        or gs.stopped_by is not None
    ):
        raise GamingBillingRepairRequiredError(
            "This paused session contains newer or inconsistent lifecycle evidence. "
            "Nothing was changed; review its audit history before billing.",
            details={
                "issue": "legacy_pause_state_inconsistent",
                "next_action": "Review this session's immutable audit history before recovery.",
            },
        )

    paused_duration_ms = completed_pause_ms(gs)
    if (
        payload.expected_status != gs.status
        or payload.expected_paused_at is not gs.paused_at
        or payload.expected_pause_version != int(gs.pause_version or 0)
        or payload.expected_end_at is not gs.end_at
        or payload.expected_order_id is not gs.order_id
        or payload.expected_billable_minutes is not gs.billable_minutes
        or payload.expected_paused_duration_ms != paused_duration_ms
        or payload.expected_amount_minor != gs.amount_minor
    ):
        raise ConflictError(
            "This legacy session changed after it was reviewed. Refresh Gaming and "
            "verify the timing and amount again."
        )
    if int(gs.paused_minutes or 0) != paused_duration_ms // 60_000:
        raise GamingBillingRepairRequiredError(
            "This session's legacy pause totals disagree. Nothing was changed; review "
            "its audit history before billing.",
            details={
                "issue": "legacy_pause_duration_inconsistent",
                "next_action": "Review the stored pause totals and source evidence before recovery.",
            },
        )
    pause_event_exists = (
        await session.execute(
            select(GamingPauseEvent.id)
            .where(
                GamingPauseEvent.company_id == tenant.company_id,
                GamingPauseEvent.gaming_session_id == gs.id,
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    if pause_event_exists is not None:
        raise GamingBillingRepairRequiredError(
            "This session has authoritative pause events and is not eligible for legacy "
            "pause resolution. Nothing was changed.",
            details={
                "issue": "authoritative_pause_history_present",
                "next_action": "Review the pause event history before any financial recovery.",
            },
        )

    ended_at = payload.ended_at.astimezone(timezone.utc)
    started_at = gs.start_at.astimezone(timezone.utc)
    server_now = datetime.now(timezone.utc)
    if ended_at < started_at:
        raise BusinessRuleError(
            "Final session time cannot be before the session started. Nothing was changed."
        )
    if ended_at > server_now + timedelta(minutes=5):
        raise BusinessRuleError(
            "Final session time is ahead of the server. Correct the time and review "
            "the evidence again; nothing was changed."
        )
    wall_duration_ms = duration_ms(ended_at - started_at)
    if paused_duration_ms > wall_duration_ms:
        raise GamingBillingRepairRequiredError(
            "The known legacy pause duration exceeds the reviewed session window. "
            "Nothing was changed; choose an end time supported by the audit evidence.",
            details={
                "issue": "legacy_pause_exceeds_session_window",
                "next_action": "Review the start, end, and known pause durations before recovery.",
            },
        )
    maximum_billable_minutes = (
        wall_duration_ms - paused_duration_ms + 59_999
    ) // 60_000
    if payload.billable_minutes > maximum_billable_minutes:
        raise BusinessRuleError(
            "Billable minutes exceed the maximum possible play time in the reviewed "
            "session window. Nothing was changed."
        )

    package_billing = is_package_billed(gs)
    amount_basis: dict[str, object]
    if package_billing and has_partial_package_snapshot(gs):
        _require_complete_package_billing_snapshot(
            gs, operation="resolved from a legacy pause"
        )
    if not package_billing:
        calculated_amount = session_amount_minor(
            payload.billable_minutes, int(gs.rate_per_hour_minor)
        )
        if payload.amount_minor != calculated_amount:
            raise BusinessRuleError(
                "Final amount does not match the server calculation for the reviewed "
                "billable minutes and locked hourly rate. Nothing was changed."
            )
        amount_basis = {
            "kind": "locked_hourly_rate",
            "rate_per_hour_minor": int(gs.rate_per_hour_minor),
        }
    elif gs.amount_minor is not None:
        if payload.amount_minor != int(gs.amount_minor):
            raise ConflictError(
                "This package session already has a locked amount. Use that amount; do not "
                "replace its original tariff."
            )
        amount_basis = {
            "kind": "existing_locked_package_total",
            "locked_amount_minor": int(gs.amount_minor),
        }
    else:
        # Missing package totals are not an invitation for free-entry repair.
        # When all immutable package snapshots exist, reconstruct the one exact
        # total from the base package, controller surcharge, and append-only
        # paid-extension chain.  If any part of that chain is absent or
        # contradictory, fail closed rather than turning an owner estimate into
        # financial fact.
        _require_complete_package_billing_snapshot(
            gs, operation="resolved from a legacy pause"
        )
        base_duration_minutes = int(gs.package_duration_minutes_snapshot)
        expected_timer_minutes = base_duration_minutes
        expected_package_amount_minor = int(gs.package_price_minor_snapshot)
        expected_package_amount_minor += extra_controller_surcharge_minor(
            extra_controllers=int(gs.extra_controllers or 0),
            duration_minutes=base_duration_minutes,
        )
        extension_rows = (
            (
                await session.execute(
                    select(GamingSessionExtension)
                    .where(
                        GamingSessionExtension.company_id == tenant.company_id,
                        GamingSessionExtension.gaming_session_id == gs.id,
                    )
                    .order_by(
                        GamingSessionExtension.created_at,
                        GamingSessionExtension.id,
                    )
                    .with_for_update()
                )
            )
            .scalars()
            .all()
        )
        for extension_row in extension_rows:
            if (
                int(extension_row.timer_before_minutes) != expected_timer_minutes
                or int(extension_row.amount_before_minor)
                != expected_package_amount_minor
            ):
                raise GamingBillingRepairRequiredError(
                    "This package session's immutable extension receipts do not form one "
                    "continuous tariff chain. Nothing was changed; review its billing "
                    "history before recovery.",
                    details={
                        "issue": "legacy_pause_package_extension_chain_inconsistent",
                        "next_action": (
                            "Review the base package and immutable extension receipts before "
                            "recovering this session."
                        ),
                    },
                )
            expected_timer_minutes = int(extension_row.timer_after_minutes)
            expected_package_amount_minor = int(extension_row.amount_after_minor)
        if (
            gs.timer_minutes is None
            or int(gs.timer_minutes) != expected_timer_minutes
        ):
            raise GamingBillingRepairRequiredError(
                "This package session's planned duration does not match its locked package "
                "and extension receipts. Nothing was changed; review its billing history "
                "before recovery.",
                details={
                    "issue": "legacy_pause_package_duration_inconsistent",
                    "next_action": (
                        "Review the planned duration and immutable extension receipts before "
                        "recovering this session."
                    ),
                },
            )
        if payload.amount_minor != expected_package_amount_minor:
            raise BusinessRuleError(
                "Final amount does not match the locked base package, controller surcharge, "
                "and paid-extension receipts. Use the server-calculated package total; "
                "nothing was changed."
            )
        amount_basis = {
            "kind": "derived_locked_package_ledger",
            "base_package_price_minor": int(gs.package_price_minor_snapshot),
            "base_duration_minutes": base_duration_minutes,
            "extra_controllers": int(gs.extra_controllers or 0),
            "extension_receipt_count": len(extension_rows),
            "derived_amount_minor": expected_package_amount_minor,
        }

    before = session_read(gs).model_dump(mode="json")
    gs.end_at = ended_at
    gs.billable_minutes = payload.billable_minutes
    gs.amount_minor = payload.amount_minor
    gs.status = "ended"
    gs.stopped_by = tenant.user_id
    await session.flush()

    response = session_read(gs)
    body = response.model_dump(mode="json")
    session.add(
        AuditLog(
            company_id=tenant.company_id,
            actor_user_id=tenant.user_id,
            terminal_id=tenant.terminal_id,
            action="gaming_session_legacy_pause_resolution",
            entity_type="GamingSession",
            entity_id=str(gs.id),
            reason=payload.reason,
            before=before,
            after={
                **body,
                "legacy_pause_resolution": {
                    "timing_evidence_reviewed": payload.timing_evidence_reviewed,
                    "known_paused_duration_ms": paused_duration_ms,
                    "maximum_billable_minutes": maximum_billable_minutes,
                    "selected_billable_minutes": payload.billable_minutes,
                    "selected_amount_minor": payload.amount_minor,
                    "selected_end_at": ended_at.isoformat(),
                    "amount_basis": amount_basis,
                    "reason": payload.reason,
                },
            },
        )
    )
    await session.flush()
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=body,
    )
    return response


@router.post("/sessions/{session_id}/repair-billing", response_model=SessionRead)
async def repair_session_billing(
    session_id: UUID,
    payload: SessionBillingRepair,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("admin.audit.read")),
) -> SessionRead:
    """Protected-owner compare-and-swap repair for a missing ended bill."""
    if not tenant.audit_access:
        raise ForbiddenError(
            "Only the protected owner can repair a stopped session's billing."
        )
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return SessionRead.model_validate(existing_response["body"])

    gs = (
        await session.execute(
            select(GamingSession)
            .where(GamingSession.id == session_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()
    if not gs or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if not station or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    if tenant.branch_id is None or station.branch_id != tenant.branch_id:
        raise BusinessRuleError(
            "The gaming session belongs to a different branch. Select its branch "
            "before repairing billing."
        )
    amendment = await _assert_package_amendment_consistent(session, gs, lock=True)
    if amendment is not None:
        raise BusinessRuleError(
            "An amended package session cannot use the legacy missing-bill repair workflow."
        )
    if gs.status != "ended":
        raise BusinessRuleError("Only an ended session can have missing billing repaired.")
    has_participant_evidence = (
        int(getattr(gs, "participant_revision", 0) or 0) > 0
        or await _has_participant_evidence(session, gs)
    )
    if has_participant_evidence:
        await _assert_participant_settlement_consistent(session, gs)
        raise BusinessRuleError(
            "Participant-settled sessions cannot use the legacy missing-bill repair workflow."
        )
    if gs.order_id is not None:
        raise BusinessRuleError(
            "This session already has a POS order. Repair the order through the "
            "accounting reconciliation workflow instead."
        )
    if gs.amount_minor != payload.expected_amount_minor:
        raise ConflictError(
            "The session billed amount changed after it was reviewed. Refresh Gaming "
            "before attempting a repair."
        )
    if gs.amount_minor is not None:
        raise ConflictError(
            "This session already has a billed amount and cannot use missing-bill repair."
        )

    before = {
        "amount_minor": None,
        "billable_minutes": gs.billable_minutes,
        "rate_per_hour_minor": int(gs.rate_per_hour_minor),
        "package_id": str(gs.package_id) if gs.package_id else None,
    }
    gs.amount_minor = payload.amount_minor
    session.add(
        AuditLog(
            actor_user_id=tenant.user_id,
            company_id=tenant.company_id,
            action="gaming_session_billing_repair",
            entity_type="GamingSession",
            entity_id=str(gs.id),
            before=before,
            after={
                **before,
                "amount_minor": payload.amount_minor,
                "reason": payload.reason,
            },
            terminal_id=tenant.terminal_id,
            reason=payload.reason,
        )
    )
    await session.flush()
    response = session_read(gs)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/legacy-outbox-resolutions",
    response_model=LegacyOutboxResolutionRead,
    status_code=status.HTTP_201_CREATED,
)
async def resolve_legacy_gaming_outbox(
    payload: LegacyOutboxResolution,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("admin.audit.read")),
) -> LegacyOutboxResolutionRead:
    """Record protected-owner evidence that unblocks a client-only legacy row.

    This deliberately creates no GamingSession, Order, payment, or guessed
    amount. If the original Start was accepted, it returns that authoritative
    session; an exact protected-owner manual-bill resolution may link the
    already-paid invoice so the session cannot be billed twice. Otherwise a
    played row must reference the real manual POS order that carries its
    financial obligation; a no-play row is an explicit owner attestation.
    """
    if not tenant.audit_access:
        raise ForbiddenError(
            "Only the protected owner can resolve a legacy gaming action."
        )
    if tenant.branch_id is None or tenant.terminal_id is None:
        raise BusinessRuleError(
            "Select the original branch and terminal before resolving this saved action."
        )

    idempotency_key, request_hash = _require_idempotency(request)
    expected_key = f"gaming-legacy-outbox-resolution:{payload.local_action_id}"
    if idempotency_key != expected_key:
        raise BusinessRuleError(
            "Idempotency-Key must be derived from this saved action's immutable local ID."
        )
    captured_started_at, captured_stopped_at = _validated_legacy_outbox_times(
        captured_started_at=payload.captured_started_at,
        captured_stopped_at=payload.captured_stopped_at,
        server_now=datetime.now(timezone.utc),
    )
    resolution_request = _legacy_resolution_request_snapshot(
        payload=payload,
        captured_started_at=captured_started_at,
        captured_stopped_at=captured_stopped_at,
        tenant=tenant,
    )
    durable_receipt = await _durable_legacy_resolution_receipt(
        session,
        payload=payload,
        request_hash=request_hash,
        request_snapshot=resolution_request,
        tenant=tenant,
    )
    if durable_receipt is not None:
        return durable_receipt

    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return LegacyOutboxResolutionRead.model_validate(existing_response["body"])

    station = (
        await session.execute(
            select(Station).where(Station.id == payload.station_id).with_for_update()
        )
    ).scalar_one_or_none()
    if not station or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    if station.branch_id != tenant.branch_id:
        raise BusinessRuleError(
            "The saved gaming action belongs to a different branch. Select that branch first."
        )

    captured_shift = (
        await _legacy_resolution_shift(
            session,
            shift_id=payload.shift_id,
            station=station,
            captured_started_at=captured_started_at,
            tenant=tenant,
        )
        if payload.shift_id is not None
        else None
    )
    (
        recovered_session,
        recovery_proof,
        original_start_key,
        stop_recovery_outcome,
        original_session_snapshot,
    ) = (
        await _authoritative_legacy_server_session(
            session,
            payload=payload,
            station=station,
            shift=captured_shift,
            captured_started_at=captured_started_at,
            captured_stopped_at=captured_stopped_at,
            tenant=tenant,
        )
    )
    reference_order: Order | None = None
    reference_payment_total_minor: int | None = None
    reference_refunded_total_minor: int | None = None
    reference_service_line_id: UUID | None = None
    reference_service_type: str | None = None
    reference_service_line_total_minor: int | None = None
    manual_order_linked_now = False
    expected_session_amount_minor: int | None = None
    expected_captured_billable_minutes: int | None = None
    server_session_cancelled_as_no_play = False
    if recovered_session is not None:
        assert original_session_snapshot is not None
        if (
            payload.resolution == "server_session_recovered"
            and payload.package_id is None
            and recovered_session.status in {"active", "paused"}
            and recovered_session.order_id is None
            and captured_stopped_at is not None
            and captured_stopped_at < recovered_session.start_at.astimezone(timezone.utc)
        ):
            raise GamingLegacyStopOwnerReviewRequiredError(
                "The retained hourly Stop predates the authoritative server Start, so "
                "the server cannot invent a billable duration. Nothing was changed; "
                "the protected owner must verify a paid manual bill or confirm no play.",
                details={
                    "reason_code": "captured_stop_precedes_authoritative_start",
                    "local_action_id": str(payload.local_action_id),
                    "captured_stopped_at": captured_stopped_at.isoformat(),
                    "authoritative_started_at": recovered_session.start_at.isoformat(),
                },
            )
        if (
            payload.resolution == "confirmed_no_play"
            and recovered_session.status in {"active", "paused"}
        ):
            await _cancel_untouched_recovered_no_play(
                session,
                gaming_session=recovered_session,
                original_snapshot=original_session_snapshot,
                payload=payload,
                captured_stopped_at=captured_stopped_at,
                tenant=tenant,
            )
            server_session_cancelled_as_no_play = True
        if payload.reference_order_id is not None:
            if (
                recovered_session.order_id is not None
                and recovered_session.order_id != payload.reference_order_id
            ):
                raise ConflictError(
                    "The recovered server session is already linked to a different POS "
                    "order. Nothing was changed."
                )
            (
                reference_order,
                reference_payment_total_minor,
                reference_refunded_total_minor,
                reference_service_line_id,
                reference_service_type,
                reference_service_line_total_minor,
            ) = await _validated_legacy_manual_order(
                session,
                reference_order_id=payload.reference_order_id,
                station=station,
                local_action_id=payload.local_action_id,
                tenant=tenant,
                recovered_session_id=recovered_session.id,
            )
            if recovered_session.status == "cancelled":
                raise ConflictError(
                    "This server row is cancelled and cannot be "
                    "linked to the paid POS order. Nothing was linked or cleared."
                )
            if is_package_billed(recovered_session):
                if (
                    recovered_session.amount_minor is None
                    or int(recovered_session.amount_minor) <= 0
                ):
                    raise ConflictError(
                        "This package session has no positive authoritative bill and "
                        "cannot be linked to the paid POS order. Nothing was changed."
                    )
                expected_session_amount_minor = int(recovered_session.amount_minor)
            else:
                if captured_stopped_at is None:
                    raise ConflictError(
                        "Hourly manual-bill recovery requires the retained Stop time. "
                        "Nothing was linked or cleared."
                    )
                expected_rate = payload.expected_rate_per_hour_minor
                assert expected_rate is not None
                (
                    expected_captured_billable_minutes,
                    expected_session_amount_minor,
                ) = _legacy_hourly_captured_amount(
                    captured_started_at=captured_started_at,
                    captured_stopped_at=captured_stopped_at,
                    rate_per_hour_minor=expected_rate,
                )
            if recovered_session.order_id is None:
                recovered_session.order_id = reference_order.id
                recovered_session.sent_to_pos_by = tenant.user_id
                recovered_session.sent_to_pos_at = datetime.now(timezone.utc)
                manual_order_linked_now = True
                session.add(
                    AuditLog(
                        actor_user_id=tenant.user_id,
                        company_id=tenant.company_id,
                        action="gaming_legacy_server_session_manual_bill_link",
                        entity_type="GamingSession",
                        entity_id=str(recovered_session.id),
                        before={"order_id": None},
                        after={
                            "order_id": str(reference_order.id),
                            "local_action_id": str(payload.local_action_id),
                            "expected_session_amount_minor": (
                                expected_session_amount_minor
                            ),
                            "expected_captured_billable_minutes": (
                                expected_captured_billable_minutes
                            ),
                            "expected_rate_per_hour_minor": (
                                payload.expected_rate_per_hour_minor
                            ),
                            "expected_amount_source": (
                                "locked_package_amount"
                                if is_package_billed(recovered_session)
                                else "captured_hourly_duration"
                            ),
                            "reference_order_total_minor": int(
                                reference_order.total_minor
                            ),
                            "reference_payment_total_minor": (
                                reference_payment_total_minor
                            ),
                            "reference_refunded_total_minor": (
                                reference_refunded_total_minor
                            ),
                            "reference_net_paid_minor": (
                                reference_payment_total_minor
                                - reference_refunded_total_minor
                            ),
                            "reference_service_line_total_minor": (
                                reference_service_line_total_minor
                            ),
                            "order_variance_minor": int(reference_order.total_minor)
                            - int(expected_session_amount_minor),
                            "service_line_variance_minor": int(
                                reference_service_line_total_minor
                            )
                            - int(expected_session_amount_minor),
                            "reference_service_line_id": str(
                                reference_service_line_id
                            ),
                        },
                        terminal_id=tenant.terminal_id,
                        reason=payload.reason,
                    )
                )
                await session.flush()
        # A real server session always wins over an attempted no-play/manual
        # attestation. This receipt only links the client row back to existing
        # authoritative state; it does not stop, cancel, bill, or otherwise
        # mutate the session.
        authoritative = session_read(recovered_session)
        resolved_at = datetime.now(timezone.utc)
        resolution_receipt = {
            "local_action_id": str(payload.local_action_id),
            "station_id": str(station.id),
            "branch_id": str(tenant.branch_id),
            "terminal_id": str(tenant.terminal_id),
            "package_id": (
                str(payload.package_id) if payload.package_id is not None else None
            ),
            "resolution": "server_session_recovered",
            "reference_order_id": (
                str(reference_order.id) if reference_order is not None else None
            ),
            "server_session": authoritative.model_dump(mode="json"),
        }
        audit = AuditLog(
            actor_user_id=tenant.user_id,
            company_id=tenant.company_id,
            action="gaming_legacy_outbox_resolution",
            entity_type="GamingLegacyOutbox",
            entity_id=str(payload.local_action_id),
            before=None,
            after={
                "resolution_idempotency_key": idempotency_key,
                "resolution_request_hash": request_hash,
                "resolution_request": resolution_request,
                "resolution_receipt": resolution_receipt,
                "local_action_id": str(payload.local_action_id),
                "station_id": str(station.id),
                "shift_id": str(recovered_session.shift_id),
                "branch_id": str(tenant.branch_id),
                "terminal_id": str(tenant.terminal_id),
                "captured_started_at": captured_started_at.isoformat(),
                "captured_stopped_at": (
                    captured_stopped_at.isoformat()
                    if captured_stopped_at is not None
                    else None
                ),
                "package_id": (
                    str(payload.package_id) if payload.package_id is not None else None
                ),
                "requested_resolution": payload.resolution,
                "requested_reference_order_id": (
                    str(payload.reference_order_id)
                    if payload.reference_order_id is not None
                    else None
                ),
                "resolution": "server_session_recovered",
                "reference_order_id": (
                    str(reference_order.id) if reference_order is not None else None
                ),
                "manual_order_linked_now": manual_order_linked_now,
                "reference_order_status": (
                    reference_order.status if reference_order is not None else None
                ),
                "reference_order_invoice_no": (
                    reference_order.invoice_no if reference_order is not None else None
                ),
                "reference_order_total_minor": (
                    int(reference_order.total_minor)
                    if reference_order is not None
                    else None
                ),
                "reference_payment_total_minor": reference_payment_total_minor,
                "reference_refunded_total_minor": reference_refunded_total_minor,
                "reference_net_paid_minor": (
                    reference_payment_total_minor
                    - reference_refunded_total_minor
                    if reference_payment_total_minor is not None
                    and reference_refunded_total_minor is not None
                    else None
                ),
                "reference_service_line_id": (
                    str(reference_service_line_id)
                    if reference_service_line_id is not None
                    else None
                ),
                "reference_service_type": reference_service_type,
                "reference_service_line_total_minor": (
                    reference_service_line_total_minor
                ),
                "expected_session_amount_minor": (
                    expected_session_amount_minor
                    if expected_session_amount_minor is not None
                    else (
                        int(recovered_session.amount_minor)
                        if recovered_session.amount_minor is not None
                        else None
                    )
                ),
                "expected_captured_billable_minutes": (
                    expected_captured_billable_minutes
                ),
                "expected_rate_per_hour_minor": (
                    payload.expected_rate_per_hour_minor
                ),
                "expected_amount_source": (
                    "locked_package_amount"
                    if reference_order is not None
                    and is_package_billed(recovered_session)
                    else (
                        "captured_hourly_duration"
                        if reference_order is not None
                        else None
                    )
                ),
                "order_variance_minor": (
                    int(reference_order.total_minor)
                    - int(expected_session_amount_minor)
                    if reference_order is not None
                    and expected_session_amount_minor is not None
                    else None
                ),
                "service_line_variance_minor": (
                    int(reference_service_line_total_minor)
                    - int(expected_session_amount_minor)
                    if reference_service_line_total_minor is not None
                    and expected_session_amount_minor is not None
                    else None
                ),
                "server_session_id": str(recovered_session.id),
                "server_session_status": recovered_session.status,
                "server_session_order_id": (
                    str(recovered_session.order_id)
                    if recovered_session.order_id is not None
                    else None
                ),
                "server_session_start_at": recovered_session.start_at.isoformat(),
                "server_session_end_at": (
                    recovered_session.end_at.isoformat()
                    if recovered_session.end_at is not None
                    else None
                ),
                "captured_stop_outcome": stop_recovery_outcome,
                "server_session_cancelled_as_no_play": (
                    server_session_cancelled_as_no_play
                ),
                "original_start_idempotency_key": original_start_key,
                "recovery_proof": recovery_proof,
            },
            terminal_id=tenant.terminal_id,
            reason=payload.reason,
            created_at=resolved_at,
        )
        session.add(audit)
        await session.flush()
        response = LegacyOutboxResolutionRead.model_validate(
            {
                **resolution_receipt,
                "receipt_id": audit.id,
                "resolved_at": resolved_at,
            }
        )
        await store_response(
            session,
            key=idempotency_key,
            status_code=status.HTTP_201_CREATED,
            body=response.model_dump(mode="json"),
        )
        return response

    if payload.resolution == "server_session_recovered":
        raise GamingLegacyServerSessionNotFoundError(
            "No authoritative server Start exists for this saved action. Nothing was "
            "changed; the protected owner may now record a verified manual bill or "
            "confirm no play.",
            details={
                "local_action_id": str(payload.local_action_id),
                "safe_to_choose_another_resolution": True,
            },
        )

    package_catalog_verified = False
    package: GamingPackage | None = None
    if payload.package_id is not None:
        package = await session.get(GamingPackage, payload.package_id)
        if package is not None:
            if (
                package.company_id != tenant.company_id
                or package.branch_id != tenant.branch_id
            ):
                raise NotFoundError("package not found")
            package_catalog_verified = True

    if payload.reference_order_id is not None:
        (
            reference_order,
            reference_payment_total_minor,
            reference_refunded_total_minor,
            reference_service_line_id,
            reference_service_type,
            reference_service_line_total_minor,
        ) = await _validated_legacy_manual_order(
            session,
            reference_order_id=payload.reference_order_id,
            station=station,
            local_action_id=payload.local_action_id,
            tenant=tenant,
        )
        if payload.package_id is None:
            assert captured_stopped_at is not None
            expected_rate = payload.expected_rate_per_hour_minor
            assert expected_rate is not None
            (
                expected_captured_billable_minutes,
                expected_session_amount_minor,
            ) = _legacy_hourly_captured_amount(
                captured_started_at=captured_started_at,
                captured_stopped_at=captured_stopped_at,
                rate_per_hour_minor=expected_rate,
            )
        elif package is not None:
            expected_session_amount_minor = int(package.price_minor)

    resolved_at = datetime.now(timezone.utc)
    resolution_receipt = {
        "local_action_id": str(payload.local_action_id),
        "station_id": str(station.id),
        "branch_id": str(tenant.branch_id),
        "terminal_id": str(tenant.terminal_id),
        "package_id": (
            str(payload.package_id) if payload.package_id is not None else None
        ),
        "resolution": payload.resolution,
        "reference_order_id": (
            str(reference_order.id) if reference_order is not None else None
        ),
        "server_session": None,
    }
    audit = AuditLog(
        actor_user_id=tenant.user_id,
        company_id=tenant.company_id,
        action="gaming_legacy_outbox_resolution",
        entity_type="GamingLegacyOutbox",
        entity_id=str(payload.local_action_id),
        before=None,
        after={
            "resolution_idempotency_key": idempotency_key,
            "resolution_request_hash": request_hash,
            "resolution_request": resolution_request,
            "resolution_receipt": resolution_receipt,
            "local_action_id": str(payload.local_action_id),
            "station_id": str(station.id),
            "shift_id": str(payload.shift_id) if payload.shift_id else None,
            "branch_id": str(tenant.branch_id),
            "terminal_id": str(tenant.terminal_id),
            "captured_started_at": captured_started_at.isoformat(),
            "captured_stopped_at": (
                captured_stopped_at.isoformat()
                if captured_stopped_at is not None
                else None
            ),
            "package_id": str(payload.package_id) if payload.package_id else None,
            "expected_rate_per_hour_minor": payload.expected_rate_per_hour_minor,
            "package_catalog_verified": package_catalog_verified,
            "original_start_idempotency_key": original_start_key,
            "recovery_proof": recovery_proof,
            "resolution": payload.resolution,
            "reference_order_id": (
                str(reference_order.id) if reference_order is not None else None
            ),
            "reference_order_status": (
                reference_order.status if reference_order is not None else None
            ),
            "reference_order_invoice_no": (
                reference_order.invoice_no if reference_order is not None else None
            ),
            "reference_order_invoice_issued_at": (
                reference_order.invoice_issued_at.isoformat()
                if reference_order is not None
                else None
            ),
            "reference_order_total_minor": (
                int(reference_order.total_minor)
                if reference_order is not None
                else None
            ),
            "reference_payment_total_minor": reference_payment_total_minor,
            "reference_refunded_total_minor": reference_refunded_total_minor,
            "reference_net_paid_minor": (
                reference_payment_total_minor - reference_refunded_total_minor
                if reference_payment_total_minor is not None
                and reference_refunded_total_minor is not None
                else None
            ),
            "reference_service_line_id": (
                str(reference_service_line_id)
                if reference_service_line_id is not None
                else None
            ),
            "reference_service_type": reference_service_type,
            "expected_captured_billable_minutes": (
                expected_captured_billable_minutes
            ),
            "expected_session_amount_minor": expected_session_amount_minor,
            "expected_amount_source": (
                "captured_hourly_duration"
                if reference_order is not None and payload.package_id is None
                else (
                    "catalog_package_amount"
                    if reference_order is not None and package is not None
                    else None
                )
            ),
            "order_variance_minor": (
                int(reference_order.total_minor)
                - int(expected_session_amount_minor)
                if reference_order is not None
                and expected_session_amount_minor is not None
                else None
            ),
            "service_line_variance_minor": (
                int(reference_service_line_total_minor)
                - int(expected_session_amount_minor)
                if reference_service_line_total_minor is not None
                and expected_session_amount_minor is not None
                else None
            ),
        },
        terminal_id=tenant.terminal_id,
        reason=payload.reason,
        created_at=resolved_at,
    )
    session.add(audit)
    await session.flush()
    response = LegacyOutboxResolutionRead.model_validate(
        {
            **resolution_receipt,
            "receipt_id": audit.id,
            "resolved_at": resolved_at,
        }
    )
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


async def _ensure_session_menu_item(
    session, *, company_id: UUID, station: Station
) -> MenuItem:
    """Get-or-create the hidden MenuItem used to bill a station's time-based
    sessions. Never shown in the normal POS menu grid (is_available=False) —
    price/tax are always taken from the session, not this item's base price.
    """
    # Serialize the first hidden-item/category creation per company. Without
    # this lock two stations of the same type can both pass the SELECT and race
    # into the company/SKU or company/category unique constraints.
    company = (
        await session.execute(
            select(Company).where(Company.id == company_id).with_for_update()
        )
    ).scalar_one_or_none()
    if company is None:
        raise NotFoundError("company not found")

    sku = f"SESSION-{station.type.upper()}"
    existing = (
        await session.execute(
            select(MenuItem).where(
                MenuItem.company_id == company_id, MenuItem.sku == sku
            )
        )
    ).scalar_one_or_none()
    if existing:
        return existing

    category = (
        await session.execute(
            select(MenuCategory).where(
                MenuCategory.company_id == company_id,
                MenuCategory.name == "Session Billing",
            )
        )
    ).scalar_one_or_none()
    if not category:
        category = MenuCategory(
            id=uuid4(), company_id=company_id, name="Session Billing", sort_order=999,
        )
        session.add(category)
        await session.flush()

    item = MenuItem(
        id=uuid4(),
        company_id=company_id,
        category_id=category.id,
        sku=sku,
        name=_SESSION_ITEM_LABEL.get(station.type, f"{station.type.title()} Session"),
        type=_MENU_TYPE_FOR_STATION.get(station.type, "gaming"),
        base_price_minor=0,
        tax_rate=station.tax_rate,
        hsn_code=station.sac_code,
        price_includes_tax=station.rate_includes_tax,
        is_available=False,
    )
    session.add(item)
    await session.flush()
    return item


async def _reprice_session_order_for_customer(
    session,
    *,
    order: Order,
    company_id: UUID,
) -> None:
    """Apply POS membership pricing after the session/order link exists.

    The local import avoids a module cycle because the API composer imports
    Gaming before POS.  Keeping this bridge patchable also makes the gaming
    route's handoff contract testable without a database.
    """
    from app.api.v1.pos.router import _reprice_unpaid_order_for_customer

    await _reprice_unpaid_order_for_customer(
        session,
        order=order,
        company_id=company_id,
    )


async def _session_pos_description(session, gaming_session: GamingSession) -> str:
    """Return an operator-readable, historically honest POS line note."""
    played_minutes = int(gaming_session.billable_minutes or 0)
    if resolved_billing_mode(gaming_session) == "legacy_ambiguous":
        return f"Legacy session · billing mode unverified · {played_minutes} min played"
    if not is_package_billed(gaming_session):
        return (
            f"{played_minutes} min @ "
            f"{gaming_session.rate_per_hour_minor / 100:.2f}/hr"
        )

    amendment = await _package_amendment_receipt(session, gaming_session)
    effective_package_id = _effective_package_value(gaming_session, "package_id")
    base_package = (
        await session.get(GamingPackage, effective_package_id)
        if effective_package_id
        else None
    )
    if amendment is not None:
        base_label = amendment.target_package_name
    elif base_package:
        base_label = base_package.name
    else:
        variant = _effective_package_value(
            gaming_session, "package_variant_snapshot"
        )
        duration = _effective_package_value(
            gaming_session, "package_duration_minutes_snapshot"
        )
        locked_details = " · ".join(
            part
            for part in (
                variant.title() if variant else None,
                f"{int(duration)} min" if duration is not None else None,
            )
            if part
        )
        base_label = f"Package session ({locked_details})" if locked_details else "Package session"
    parts = [base_label]
    if amendment is not None:
        parts.append(
            "amended 60→30 min "
            f"({int(amendment.original_package_price_minor) / 100:.2f}→"
            f"{int(amendment.target_package_price_minor) / 100:.2f})"
        )
    extension_rows = (
        await session.execute(
            select(GamingSessionExtension)
            .where(
                GamingSessionExtension.company_id == gaming_session.company_id,
                GamingSessionExtension.gaming_session_id == gaming_session.id,
            )
            .order_by(
                GamingSessionExtension.created_at,
                GamingSessionExtension.id,
            )
        )
    ).scalars().all()
    if extension_rows:
        grouped: dict[tuple[str, int, int], int] = {}
        for row in extension_rows:
            key = (row.package_name, int(row.duration_minutes), int(row.total_minor))
            grouped[key] = grouped.get(key, 0) + 1
        summaries: list[str] = []
        for (name, duration, total_minor), count in list(grouped.items())[:3]:
            prefix = f"{count}× " if count > 1 else ""
            summaries.append(
                f"{prefix}{name} (+{count * duration} min, "
                f"{count * total_minor / 100:.2f})"
            )
        if len(grouped) > 3:
            summaries.append(f"+{len(grouped) - 3} more extension types")
        parts.extend(summaries)
    else:
        # Pre-0038 sessions have no item ledger. Preserve an honest aggregate
        # derived from the locked timer without inventing package names/prices.
        timer_minutes = int(gaming_session.timer_minutes or 0)
        base_minutes = int(
            _effective_package_value(
                gaming_session, "package_duration_minutes_snapshot"
            )
            or (base_package.duration_minutes if base_package else timer_minutes)
        )
        extension_minutes = max(0, timer_minutes - base_minutes)
        if extension_minutes:
            parts.append(f"{extension_minutes} min paid extension (legacy aggregate)")
    parts.append(f"{played_minutes} min played")
    extra_controllers = int(getattr(gaming_session, "extra_controllers", 0) or 0)
    if extra_controllers:
        suffix = "controller" if extra_controllers == 1 else "controllers"
        parts.append(f"{extra_controllers} extra {suffix}")
    settlement = (
        await session.execute(
            select(GamingParticipantSettlement).where(
                GamingParticipantSettlement.company_id == gaming_session.company_id,
                GamingParticipantSettlement.gaming_session_id == gaming_session.id,
            )
        )
    ).scalar_one_or_none()
    if settlement is not None:
        parts.append(
            f"base + extensions {int(settlement.base_amount_minor) / 100:.2f}"
        )
        parts.append(
            f"friend controller surcharge {int(settlement.guest_charge_minor) / 100:.2f}"
        )
    return " · ".join(parts)


async def _create_session_pos_order(
    session,
    *,
    gaming_session: GamingSession,
    station: Station,
    target_shift: Shift,
    company_id: UUID,
    opened_by: UUID,
) -> Order:
    """Create one held POS order without rewriting session provenance."""
    item = await _ensure_session_menu_item(
        session,
        company_id=company_id,
        station=station,
    )

    tax_rate = Decimal(
        str(
            gaming_session.tax_rate
            if gaming_session.tax_rate is not None
            else station.tax_rate
        )
    )
    rate_includes_tax = (
        gaming_session.rate_includes_tax
        if gaming_session.rate_includes_tax is not None
        else station.rate_includes_tax
    )
    amount_minor = _require_repaired_ended_amount(gaming_session)
    stable_customer_id = gaming_session.customer_id
    priced = await OrderPricingService(session).price_time_based_line(
        company_id=company_id,
        branch_id=target_shift.branch_id,
        amount_minor=amount_minor,
        tax_rate=tax_rate,
        rate_includes_tax=rate_includes_tax,
        customer_id=stable_customer_id,
        customer_phone=gaming_session.customer_phone,
        item_type=_MENU_TYPE_FOR_STATION.get(station.type, "gaming"),
    )
    order_total_minor, round_off_minor = _round_to_rupee(priced.total_minor)

    now = datetime.now(timezone.utc)
    note = await _session_pos_description(session, gaming_session)
    customer_id: UUID | None = None
    if stable_customer_id is not None:
        linked_customer = (
            await session.execute(
                select(Customer).where(
                    Customer.id == stable_customer_id,
                    Customer.company_id == company_id,
                )
            )
        ).scalar_one_or_none()
        if linked_customer is None:
            raise BusinessRuleError(
                "The session's customer link is outside this company or missing. "
                "A protected owner must repair it before POS handoff."
            )
        customer_id = linked_customer.id

    order = Order(
        id=uuid4(),
        company_id=company_id,
        branch_id=target_shift.branch_id,
        terminal_id=target_shift.terminal_id,
        shift_id=target_shift.id,
        opened_by=opened_by,
        table_id=None,
        type="session",
        status="held",
        opened_at=now,
        held_at=now,
        subtotal_minor=priced.taxable_minor,
        cgst_minor=priced.cgst_minor,
        sgst_minor=priced.sgst_minor,
        igst_minor=priced.igst_minor,
        cess_minor=0,
        discount_minor=priced.discount_minor,
        tax_minor=priced.cgst_minor + priced.sgst_minor + priced.igst_minor,
        round_off_minor=round_off_minor,
        total_minor=order_total_minor,
        customer_name=gaming_session.customer_name,
        customer_phone=gaming_session.customer_phone,
        customer_id=customer_id,
        customer_directory_revision=gaming_session.customer_directory_revision,
        notes=f"{station.name} — {note}",
    )
    session.add(order)
    await session.flush()

    # Link the source row before any staged OrderLine insert. Migration 0055's
    # snapshot trigger resolves an add-on through GamingSession.order_id; both
    # the link and every copied line remain atomic with this transaction.
    gaming_session.order_id = order.id
    gaming_session.sent_to_pos_by = opened_by
    gaming_session.sent_to_pos_at = now
    await session.flush()

    gaming_line = OrderLine(
        id=uuid4(),
        order_id=order.id,
        menu_item_id=item.id,
        menu_item_name_snapshot=item.name,
        menu_item_type_snapshot=item.type,
        qty=1,
        unit_price_minor=priced.total_minor,
        line_total_minor=priced.total_minor,
        discount_minor=priced.discount_minor,
        hsn_or_sac=(
            gaming_session.sac_code or station.sac_code or item.hsn_code or ""
        ),
        tax_rate=float(tax_rate),
        taxable_value_minor=priced.taxable_minor,
        cgst_minor=priced.cgst_minor,
        sgst_minor=priced.sgst_minor,
        igst_minor=priced.igst_minor,
        cess_minor=0,
        note=note,
    )
    session.add(gaming_line)

    active_addons = (
        await session.execute(
            select(GamingSessionAddon)
            .where(
                GamingSessionAddon.company_id == company_id,
                GamingSessionAddon.gaming_session_id == gaming_session.id,
                GamingSessionAddon.voided_at.is_(None),
            )
            .order_by(GamingSessionAddon.created_at, GamingSessionAddon.id)
            .with_for_update()
        )
    ).scalars().all()
    copied_addons: list[tuple[GamingSessionAddon, OrderLine]] = []
    for addon in active_addons:
        copied_line = OrderLine(
            id=uuid4(),
            order_id=order.id,
            client_line_id=addon.client_line_id,
            menu_item_id=addon.menu_item_id,
            menu_item_name_snapshot=addon.menu_item_name_snapshot,
            menu_item_type_snapshot=addon.menu_item_type_snapshot,
            variant_id=addon.variant_id,
            variant_snapshot=addon.variant_snapshot,
            modifiers=addon.modifiers,
            qty=addon.qty,
            unit_price_minor=addon.unit_price_minor,
            line_total_minor=addon.line_total_minor,
            discount_minor=addon.discount_minor,
            hsn_or_sac=addon.hsn_or_sac,
            tax_rate=addon.tax_rate,
            taxable_value_minor=addon.taxable_value_minor,
            cgst_minor=addon.cgst_minor,
            sgst_minor=addon.sgst_minor,
            igst_minor=addon.igst_minor,
            cess_minor=addon.cess_minor,
            note=addon.note,
            # Gaming-centre snacks are handed directly to the customer. They
            # remain real POS/inventory lines but must never become live KDS
            # work when the combined bill is paid later.
            kitchen_status="served",
            kitchen_released_at=addon.created_at,
            kitchen_round_no=1,
            kitchen_served_at=addon.created_at,
            created_at=addon.created_at,
        )
        session.add(copied_line)
        copied_addons.append((addon, copied_line))
    await session.flush()

    if order.customer_phone:
        await _reprice_session_order_for_customer(
            session,
            order=order,
            company_id=company_id,
        )
        # Membership allowance reservation is owned by the normal POS bridge,
        # but an add-on's add-time server price is immutable financial intent.
        # Restore those exact staged line amounts if membership state changed
        # between consumption and handoff.
        for addon, copied_line in copied_addons:
            copied_line.unit_price_minor = addon.unit_price_minor
            copied_line.line_total_minor = addon.line_total_minor
            copied_line.discount_minor = addon.discount_minor
            copied_line.taxable_value_minor = addon.taxable_value_minor
            copied_line.cgst_minor = addon.cgst_minor
            copied_line.sgst_minor = addon.sgst_minor
            copied_line.igst_minor = addon.igst_minor
            copied_line.cess_minor = addon.cess_minor

    if copied_addons:
        from app.api.v1.pos.router import _reaggregate_active_order_lines

        await _reaggregate_active_order_lines(
            session,
            order=order,
            company_id=company_id,
        )
    await session.flush()
    return order


@router.get(
    "/sessions/{session_id}/void-retention-targets",
    response_model=list[PosTargetShiftRead],
)
async def list_session_void_retention_targets(
    session_id: UUID,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.write", "pos.read")),
) -> list[PosTargetShiftRead]:
    """Discover candidate tills for consumed add-ons retained by an unlinked Void.

    This is not POS handoff: running sessions and the same open Hybrid shift
    are eligible. The cancellation command still locks and revalidates the
    source, target, billing revisions, add-ons and reason before any write.
    """
    gs = await session.get(GamingSession, session_id)
    if not gs or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if not station or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    if gs.order_id is not None:
        if not has_owner_role(tenant.roles):
            raise ForbiddenError("Only an Owner can void a gaming charge after it reaches POS.")
        raise BusinessRuleError(
            "This session has reached POS. Void its exact unpaid gaming charge from the Owner POS review."
        )
    source_shift = _require_void_source_authority(
        await session.get(Shift, gs.shift_id), station=station, tenant=tenant,
    )
    if gs.status not in {"active", "paused", "ended"}:
        raise BusinessRuleError(f"cannot cancel a session in status={gs.status}")
    if source_shift.status != "open" and (
        not has_owner_role(tenant.roles) or gs.status != "ended"
    ):
        raise BusinessRuleError("An Owner may only void a legacy ended session after its shift closed.")

    # Unlike handoff destinations, the source Hybrid shift is intentionally
    # included: its consumed items remain payable after Gaming time is voided.
    rows = (
        await session.execute(
            select(Shift, Terminal, User)
            .join(Terminal, (Terminal.id == Shift.terminal_id) & (Terminal.branch_id == Shift.branch_id))
            .join(User, User.id == Shift.opened_by)
            .where(
                Shift.company_id == tenant.company_id,
                Shift.branch_id == station.branch_id,
                Shift.status == "open",
                Terminal.is_active.is_(True),
                Terminal.purpose.in_(_POS_DESTINATION_TERMINAL_PURPOSES),
                User.company_id == tenant.company_id,
            )
            .order_by(Terminal.name, Shift.opened_at, Shift.id)
        )
    ).all()
    return [
        PosTargetShiftRead(
            shift_id=target.id,
            terminal_id=terminal.id,
            terminal_name=terminal.name,
            opened_by=opener.id,
            opened_by_name=opener.name,
            opened_at=target.opened_at,
        )
        for target, terminal, opener in rows
    ]


@router.get(
    "/sessions/{session_id}/pos-target-shifts",
    response_model=list[PosTargetShiftRead],
)
async def list_session_pos_target_shifts(
    session_id: UUID,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.write", "pos.read")),
) -> list[PosTargetShiftRead]:
    """List explicit, currently eligible POS destinations for one session.

    The source gaming shift remains the session's provenance.  A destination
    is another open terminal shift in the same company and branch; listing it
    does not make held orders branch-wide or grant checkout authority there.
    """
    if tenant.terminal_id is None:
        raise BusinessRuleError(
            "Select the gaming terminal used by this device before choosing a POS till."
        )
    if tenant.branch_id is None:
        raise BusinessRuleError(
            "This account has no branch assigned. Assign one before choosing a POS till."
        )

    gs = await session.get(GamingSession, session_id)
    if not gs or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if not station or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    if gs.order_id is not None:
        raise BusinessRuleError("This session was already sent to POS.")
    if gs.status != "ended":
        raise BusinessRuleError("Stop the session before choosing a POS till.")
    await _require_session_pos_eligible(session, gaming_session=gs)

    source_shift = await session.get(Shift, gs.shift_id)
    source_shift = require_open_operational_shift(
        source_shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="choosing a POS till for this gaming session",
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )
    await _require_terminal_purpose(
        session,
        tenant=tenant,
        allowed=_GAMING_SOURCE_TERMINAL_PURPOSES,
        invalid_message=(
            "This terminal is not configured to host gaming sessions. "
            "Select the Gaming Area terminal."
        ),
    )

    rows = (
        await session.execute(
            select(Shift, Terminal, User)
            .join(
                Terminal,
                (Terminal.id == Shift.terminal_id)
                & (Terminal.branch_id == Shift.branch_id),
            )
            .join(User, User.id == Shift.opened_by)
            .where(
                Shift.company_id == tenant.company_id,
                Shift.branch_id == tenant.branch_id,
                Shift.status == "open",
                Shift.id != source_shift.id,
                Shift.terminal_id != source_shift.terminal_id,
                Terminal.is_active.is_(True),
                Terminal.purpose.in_(_POS_DESTINATION_TERMINAL_PURPOSES),
                User.company_id == tenant.company_id,
            )
            .order_by(Terminal.name, Shift.opened_at, Shift.id)
        )
    ).all()
    return [
        PosTargetShiftRead(
            shift_id=target_shift.id,
            terminal_id=terminal.id,
            terminal_name=terminal.name,
            opened_by=opener.id,
            opened_by_name=opener.name,
            opened_at=target_shift.opened_at,
        )
        for target_shift, terminal, opener in rows
    ]


@router.post(
    "/sessions/{session_id}/handoff-to-pos",
    response_model=SessionPosHandoffRead,
    status_code=status.HTTP_201_CREATED,
)
async def handoff_session_to_pos(
    session_id: UUID,
    payload: SessionPosHandoff,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.write", "pos.read")),
) -> SessionPosHandoffRead:
    """Create a held order on an explicitly selected POS terminal shift.

    This is the normal open-source-shift path for a gaming area and a café POS
    using separate logical terminals.  The gaming session keeps its original
    shift; only the held order belongs to the destination drawer.
    """
    if tenant.terminal_id is None:
        raise BusinessRuleError(
            "Select the gaming terminal used by this device before sending to POS."
        )
    if tenant.branch_id is None:
        raise BusinessRuleError(
            "This account has no branch assigned. Assign one before sending to POS."
        )

    gs = (
        await session.execute(
            select(GamingSession)
            .where(GamingSession.id == session_id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if not gs or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    station = await session.get(Station, gs.station_id)
    if not station or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")

    source_shift = await session.get(Shift, gs.shift_id)
    source_shift = require_operational_shift_scope(
        source_shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="sending this gaming session to another POS terminal",
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )

    if gs.order_id is not None:
        existing_order = await session.get(Order, gs.order_id)
        if existing_order is None or existing_order.company_id != tenant.company_id:
            raise NotFoundError("Order not found for this company.")
        if existing_order.branch_id != tenant.branch_id:
            raise BusinessRuleError("Order belongs to a different branch.")
        if existing_order.shift_id != payload.target_shift_id:
            raise ConflictError(
                "This session was already sent to a different POS shift. "
                "Refresh Gaming and open the linked held order."
            )
        return SessionPosHandoffRead(
            order_id=existing_order.id,
            amount_minor=int(existing_order.total_minor),
            source_shift_id=source_shift.id,
            source_terminal_id=source_shift.terminal_id,
            target_shift_id=existing_order.shift_id,
            target_terminal_id=existing_order.terminal_id,
            already_linked=True,
        )

    if gs.status != "ended":
        raise BusinessRuleError("Stop the session before sending it to POS.")
    await _require_session_pos_eligible(session, gaming_session=gs)
    await _require_terminal_purpose(
        session,
        tenant=tenant,
        allowed=_GAMING_SOURCE_TERMINAL_PURPOSES,
        invalid_message=(
            "This terminal is not configured to host gaming sessions. "
            "Select the Gaming Area terminal."
        ),
    )

    # Lock both shifts in UUID order. Two simultaneous A->B and B->A handoffs
    # must never deadlock by taking the same pair in opposite orders.
    shift_ids = sorted({source_shift.id, payload.target_shift_id}, key=str)
    locked_shifts = (
        await session.execute(
            select(Shift)
            .where(Shift.id.in_(shift_ids))
            .order_by(Shift.id)
            .with_for_update()
            # ``source_shift`` was read above for tenant scoping. Refresh it
            # under the lock so a concurrent close cannot leave this request
            # validating a stale in-memory ``status == open`` value.
            .execution_options(populate_existing=True)
        )
    ).scalars().all()
    shifts_by_id = {shift.id: shift for shift in locked_shifts}
    source_shift = require_open_operational_shift(
        shifts_by_id.get(gs.shift_id),
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="handing this gaming session to POS",
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )
    target_shift = shifts_by_id.get(payload.target_shift_id)
    if target_shift is None or target_shift.company_id != tenant.company_id:
        raise NotFoundError("Target POS shift not found for this company.")
    if target_shift.branch_id != tenant.branch_id:
        raise BusinessRuleError("Target POS shift belongs to a different branch.")
    if target_shift.branch_id != station.branch_id:
        raise BusinessRuleError(
            "Target POS shift branch does not match the gaming station branch."
        )
    if target_shift.status != "open":
        raise BusinessRuleError(
            "The selected POS shift is not open. Refresh the till list and choose an open shift."
        )
    if target_shift.id == source_shift.id:
        raise BusinessRuleError(
            "The selected shift is this gaming terminal's shift. Use Send to POS normally."
        )
    if target_shift.terminal_id == source_shift.terminal_id:
        raise BusinessRuleError(
            "Choose a shift on another terminal for a cross-terminal handoff."
        )

    target_terminal = await session.get(Terminal, target_shift.terminal_id)
    if target_terminal is None or target_terminal.branch_id != target_shift.branch_id:
        raise BusinessRuleError(
            "The selected POS terminal is not valid for this shop. Refresh the till list."
        )
    if getattr(target_terminal, "is_active", True) is False:
        raise BusinessRuleError(
            "The selected POS workspace is archived. Refresh the till list and use "
            "the active Hybrid workspace."
        )
    if target_terminal.purpose not in _POS_DESTINATION_TERMINAL_PURPOSES:
        raise BusinessRuleError(
            "The selected terminal cannot receive POS bills. Choose an open Cafe POS "
            "or Hybrid terminal shift."
        )

    source_shift_id = source_shift.id
    source_terminal_id = source_shift.terminal_id
    order = await _create_session_pos_order(
        session,
        gaming_session=gs,
        station=station,
        target_shift=target_shift,
        company_id=tenant.company_id,
        opened_by=tenant.user_id,
    )
    audit_reason = "Explicit cross-terminal Gaming to POS handoff"
    session.add(
        AuditLog(
            actor_user_id=tenant.user_id,
            company_id=tenant.company_id,
            action="gaming_session_handoff_to_pos",
            entity_type="GamingSession",
            entity_id=str(gs.id),
            before={
                "source_shift_id": str(source_shift_id),
                "source_terminal_id": str(source_terminal_id),
                "order_id": None,
            },
            after={
                "source_shift_id": str(source_shift_id),
                "source_terminal_id": str(source_terminal_id),
                "target_shift_id": str(target_shift.id),
                "target_terminal_id": str(target_shift.terminal_id),
                "order_id": str(order.id),
            },
            terminal_id=tenant.terminal_id,
            reason=audit_reason,
        )
    )
    await session.flush()
    return SessionPosHandoffRead(
        order_id=order.id,
        amount_minor=int(order.total_minor),
        source_shift_id=source_shift_id,
        source_terminal_id=source_terminal_id,
        target_shift_id=target_shift.id,
        target_terminal_id=target_shift.terminal_id,
        already_linked=False,
    )


async def _session_send_result(session, tenant: TenantContext, order: Order, *, include_order: bool) -> dict:
    result = {"order_id": str(order.id), "amount_minor": int(order.total_minor)}
    if include_order and await has_permission(session, tenant, "pos.read"):
        from app.api.v1.pos.router import _build_order_read, _require_order_read_visibility

        _require_order_read_visibility(order, tenant)
        # Inserting order lines advances the order version in a PostgreSQL trigger.
        # SQLAlchemy still holds the version from the original order INSERT.
        await session.refresh(order, attribute_names=["checkout_version"])
        detail = await _build_order_read(session, order)
        result["order"] = dict(
            detail.model_dump(mode="json"), terminal_id=str(order.terminal_id), shift_id=str(order.shift_id)
        )
    return result


@router.post("/sessions/{session_id}/send-to-pos", status_code=status.HTTP_201_CREATED)
async def send_session_to_pos(
    session_id: UUID,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.write")),
    include_order: bool = False,
) -> dict:
    """Turn a stopped session's computed amount into a held POS order,
    ready for a cashier to find and bill — replacing the old manual
    re-entry workaround."""
    gs = (
        await session.execute(
            select(GamingSession).where(GamingSession.id == session_id).with_for_update()
        )
    ).scalar_one_or_none()
    if not gs or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")
    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required for POS writes")
    if tenant.branch_id is None:
        raise BusinessRuleError("token has no branch_id")

    station = await session.get(Station, gs.station_id)
    if not station or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")

    if gs.order_id is not None:
        existing_order = await session.get(Order, gs.order_id)
        existing_order = require_operational_order(
            existing_order,
            company_id=tenant.company_id,
            branch_id=tenant.branch_id,
            terminal_id=tenant.terminal_id,
            operation="resuming a session sent to POS",
        )
        return await _session_send_result(session, tenant, existing_order, include_order=include_order)
    if gs.status != "ended":
        raise BusinessRuleError("stop the session before sending it to POS")
    await _require_session_pos_eligible(session, gaming_session=gs)

    shift = (
        await session.execute(
            select(Shift).where(Shift.id == gs.shift_id).with_for_update()
        )
    ).scalar_one_or_none()
    # A closed source shift is precisely the recoverable condition. Detect it
    # after tenant/branch validation but before comparing terminals: the
    # protected owner may intentionally recover an old terminal's session onto
    # the current operational terminal through the dedicated endpoint.
    if shift is None or shift.company_id != tenant.company_id:
        raise NotFoundError("Shift not found for this company.")
    if shift.branch_id != station.branch_id:
        raise BusinessRuleError(
            "Shift branch does not match the gaming station branch."
        )
    if shift.branch_id != tenant.branch_id:
        raise BusinessRuleError("Shift belongs to a different branch.")
    if shift.status != "open":
        raise GamingSourceShiftClosedError(
            "The session's original shift is closed. Ask the protected owner to "
            "reconcile this stopped session to the current terminal's open shift."
        )
    shift = require_operational_shift_scope(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="sending a session to POS",
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )
    await _require_terminal_purpose(
        session,
        tenant=tenant,
        allowed=_POS_DESTINATION_TERMINAL_PURPOSES,
        invalid_message=(
            "This terminal is configured for Gaming only. Use the cross-terminal "
            "Send to POS handoff and choose an open Cafe POS shift."
        ),
    )

    order = await _create_session_pos_order(
        session,
        gaming_session=gs,
        station=station,
        target_shift=shift,
        company_id=tenant.company_id,
        opened_by=tenant.user_id,
    )
    record_operation(
        session, company_id=tenant.company_id, actor_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id, action="gaming_session_sent_to_pos",
        entity_type="GamingSession", entity_id=gs.id, source_reference=order.invoice_no,
        after={"order_id": str(order.id), "gaming_session_id": str(gs.id),
               "amount_minor": int(order.total_minor), "status": "held"},
    )
    return await _session_send_result(session, tenant, order, include_order=include_order)


@router.post(
    "/sessions/{session_id}/reconcile-to-pos",
    response_model=SessionReconcileToPosRead,
    status_code=status.HTTP_201_CREATED,
)
async def reconcile_session_to_pos(
    session_id: UUID,
    payload: SessionReconcileToPos,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("admin.audit.read")),
) -> SessionReconcileToPosRead:
    """Move an ended bill off a closed source shift without rewriting history."""
    if not tenant.audit_access:
        raise ForbiddenError(
            "Only the protected owner can reconcile a stopped session to another shift."
        )
    if tenant.terminal_id is None:
        raise BusinessRuleError(
            "Select the POS terminal used by this device before reconciling a session."
        )
    if tenant.branch_id is None:
        raise BusinessRuleError(
            "This account has no branch assigned. Assign one before reconciling a session."
        )

    gs = (
        await session.execute(
            select(GamingSession).where(GamingSession.id == session_id).with_for_update()
        )
    ).scalar_one_or_none()
    if not gs or gs.company_id != tenant.company_id:
        raise NotFoundError("session not found")

    station = await session.get(Station, gs.station_id)
    if not station or station.company_id != tenant.company_id:
        raise NotFoundError("station not found")
    if station.branch_id != tenant.branch_id:
        raise BusinessRuleError(
            "The gaming station belongs to a different branch than this terminal."
        )

    if gs.order_id is not None:
        existing_order = await session.get(Order, gs.order_id)
        existing_order = require_operational_order(
            existing_order,
            company_id=tenant.company_id,
            branch_id=tenant.branch_id,
            terminal_id=tenant.terminal_id,
            operation="resuming a reconciled session sent to POS",
        )
        return SessionReconcileToPosRead(
            order_id=existing_order.id,
            amount_minor=int(existing_order.total_minor),
            source_shift_id=gs.shift_id,
            target_shift_id=existing_order.shift_id,
            already_linked=True,
        )
    if gs.status != "ended":
        raise BusinessRuleError(
            "Only an ended session can be reconciled. Stop the session first."
        )
    await _require_session_pos_eligible(session, gaming_session=gs)

    source_shift = await session.get(Shift, gs.shift_id)
    if not source_shift or source_shift.company_id != tenant.company_id:
        raise NotFoundError("The session's original shift was not found for this company.")
    if source_shift.branch_id != station.branch_id:
        raise BusinessRuleError(
            "The session's original shift does not match the gaming station branch."
        )
    if source_shift.status == "open":
        raise BusinessRuleError(
            "The session's original shift is still open. Use Send to POS normally."
        )
    if source_shift.status not in {"closed", "reconciled"}:
        raise BusinessRuleError(
            "The session's original shift has an unsupported status and cannot be reconciled."
        )

    target_shift = (
        await session.execute(
            select(Shift).where(Shift.id == payload.target_shift_id).with_for_update()
        )
    ).scalar_one_or_none()
    target_shift = require_open_operational_shift(
        target_shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="reconciling a stopped session to POS",
        resource_branch_id=station.branch_id,
        resource_name="gaming station",
    )

    source_shift_id = gs.shift_id
    order = await _create_session_pos_order(
        session,
        gaming_session=gs,
        station=station,
        target_shift=target_shift,
        company_id=tenant.company_id,
        opened_by=tenant.user_id,
    )
    session.add(
        AuditLog(
            actor_user_id=tenant.user_id,
            company_id=tenant.company_id,
            action="gaming_session_reconcile_to_pos",
            entity_type="GamingSession",
            entity_id=str(gs.id),
            before={
                "source_shift_id": str(source_shift_id),
                "order_id": None,
            },
            after={
                "source_shift_id": str(source_shift_id),
                "target_shift_id": str(target_shift.id),
                "order_id": str(order.id),
                "reason": payload.reason,
            },
            terminal_id=tenant.terminal_id,
            reason=payload.reason,
        )
    )
    await session.flush()
    return SessionReconcileToPosRead(
        order_id=order.id,
        amount_minor=int(order.total_minor),
        source_shift_id=source_shift_id,
        target_shift_id=target_shift.id,
        already_linked=False,
    )


def _booking_read(bk: GamingBooking, *, station_code: str) -> BookingRead:
    return BookingRead(
        id=bk.id, station_id=bk.station_id, station_code=station_code,
        starts_at=bk.starts_at, ends_at=bk.ends_at, guest_name=bk.guest_name,
        contact=bk.contact, party_size=bk.party_size, deposit_minor=bk.deposit_minor,
        status=bk.status, created_at=bk.created_at,
    )


@router.get("/bookings", response_model=list[BookingRead])
async def list_bookings(
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.read")),
    from_date: date | None = None,
    to_date: date | None = None,
    status_filter: list[str] | None = Query(default=None, alias="status"),
    limit: int = Query(default=200, ge=1, le=500),
) -> list[BookingRead]:
    """List station bookings for the current branch, soonest first.

    Defaults to upcoming only (starts_at from today onward, local time) so a
    booking made months ago doesn't clutter the staff view forever — pass an
    explicit `from_date` to look further back. `to_date` is optional and
    unbounded when omitted.
    """
    branch_id = _current_gaming_branch_id(tenant)
    stmt = (
        select(GamingBooking, Station.code)
        .join(Station, Station.id == GamingBooking.station_id)
        .where(
            Station.company_id == tenant.company_id,
            Station.branch_id == branch_id,
        )
    )
    if status_filter:
        stmt = stmt.where(GamingBooking.status.in_(status_filter))
    timezone_name = await company_timezone(session, tenant.company_id)
    f_d = from_date or local_today(timezone_name)
    f_dt, _ = local_date_bounds_utc(f_d, f_d, timezone_name)
    stmt = stmt.where(GamingBooking.starts_at >= f_dt)
    if to_date:
        _, t_dt = local_date_bounds_utc(to_date, to_date, timezone_name)
        stmt = stmt.where(GamingBooking.starts_at < t_dt)
    stmt = stmt.order_by(GamingBooking.starts_at.asc()).limit(limit)
    rows = (await session.execute(stmt)).all()
    return [_booking_read(bk, station_code=code) for bk, code in rows]


@router.post("/bookings", status_code=status.HTTP_201_CREATED)
async def create_booking(
    payload: BookingCreate,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> dict:
    if payload.ends_at <= payload.starts_at:
        raise BusinessRuleError("ends_at must be after starts_at")
    branch_id = _current_gaming_branch_id(tenant)
    station = await _operational_station(
        session,
        company_id=tenant.company_id,
        branch_id=branch_id,
        station_id=payload.station_id,
        for_update=True,
    )
    if not station:
        raise NotFoundError("station not found")
    if not station.is_active:
        raise BusinessRuleError("station is not active")
    bk = GamingBooking(
        id=uuid4(),
        station_id=payload.station_id,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        guest_name=payload.guest_name,
        contact=payload.contact,
        party_size=payload.party_size,
        deposit_minor=payload.deposit_minor,
        status="held",
        created_by=tenant.user_id,
    )
    session.add(bk)
    try:
        # The EXCLUDE constraint at the DB level rejects overlapping bookings.
        # Flushing here (rather than letting it surface at the implicit
        # request-boundary commit) lets us turn that into a clean 409 instead
        # of an unhandled IntegrityError reaching the generic 500 handler.
        await session.flush()
    except IntegrityError as exc:
        await session.rollback()
        raise ConflictError(
            "This station is already booked for that time slot."
        ) from exc
    return {"id": str(bk.id), "status": bk.status}


@router.patch("/bookings/{booking_id}/status", response_model=BookingRead)
async def update_booking_status(
    booking_id: UUID,
    payload: BookingStatusUpdate,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("gaming.write")),
) -> BookingRead:
    branch_id = _current_gaming_branch_id(tenant)
    bk = await _tenant_booking(
        session,
        company_id=tenant.company_id,
        branch_id=branch_id,
        booking_id=booking_id,
        for_update=True,
    )
    if not bk:
        raise NotFoundError("booking not found")
    allowed = _BOOKING_TRANSITIONS.get(bk.status, set())
    if payload.status not in allowed:
        raise ConflictError(
            f"cannot change booking from '{bk.status}' to '{payload.status}'"
        )
    bk.status = payload.status
    await session.flush()
    station_code = (
        await session.execute(select(Station.code).where(Station.id == bk.station_id))
    ).scalar_one()
    return _booking_read(bk, station_code=station_code)
