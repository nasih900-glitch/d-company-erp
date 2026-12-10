"""POS endpoints — orders, payments, refunds, shifts.

Skeleton: validation + DB scaffolding wired. The full order pipeline
(recipe deduction, journal posting, receipt rendering) is deferred to
the POS deep build.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
from datetime import UTC, date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Header,
    Query,
    Request,
    Response,
    status,
)
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)
from sqlalchemy import exists, func, or_, select, text, tuple_
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.orm import aliased

from app.core.cleanup_replay_fence import (
    refuse_retired_action_replay,
    refuse_versioned_shift_opening_replay,
)
from app.services.finance.tender_corrections import effective_payment_method, corrections_for_payments
from app.services.pos.receipt_correction_projection import (
    correction_metadata, corrections_for_orders, require_uncorrected_receipt,
)
from app.models import PaymentTenderCorrection
from app.core.db import SessionDep
from app.core.errors import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    IdempotencyConflict,
    NotFoundError,
)
from app.core.idempotency import check_or_reserve, store_response
from app.core.logging import get_logger
from app.core.permissions import require_permission, requires
from app.core.roles import has_owner_role
from app.core.tenant import TenantContext
from app.core.timezone import company_timezone, local_date_bounds_utc, local_today
from app.models import (
    AuditLog,
    Branch,
    Company,
    Customer,
    CustomerGamingRankAward,
    CustomerMembership,
    CustomerSpendReconciliation,
    Floor,
    GamingParticipantSettlement,
    GamingSession,
    GamingSessionAddon,
    GamingSessionExtension,
    GamingSessionPackageAmendment,
    GamingVoidAddonLine,
    GamingVoidReceipt,
    GamingRetainedBillCorrection,
    StockMovement,
    MembershipBenefitReservation,
    MembershipPayment,
    MembershipPaymentRequest,
    MembershipPaymentRequestResolution,
    MembershipRefund,
    MembershipRefundAttemptRecovery,
    MembershipRefundAttemptResolution,
    MembershipRefundResolution,
    MembershipRefundSettlement,
    MembershipTier,
    MenuItem,
    Order,
    OrderLine,
    Payment,
    PointsRedemption,
    PosRefundCashHandoff,
    PosRefundCashHandoffCompletion,
    PosRefundEvidenceReconciliation,
    PosRefundProviderPayoutStart,
    PosRefundProviderSettlement,
    PosRefundRequest,
    PosRefundWithdrawal,
    Refund,
    Shift,
    Station,
    Table,
    Terminal,
    User,
)
from app.schemas.paid_bill_amendment import PaidBillReceiptSummary
from app.schemas.pos import OrderModifierSnapshotRead, OrderVariantSnapshotRead
from app.services.audit.events import record_operation
from app.services.customers.deletion_fence import (
    MAX_DIRECTORY_REVISION,
    CustomerDirectoryFence,
    lock_customer_directory,
)
from app.services.gaming.billing_mode import is_package_billed
from app.services.gaming.void import (
    require_exact_addon_line_mapping,
    require_exact_reviewed_order_aggregate,
)
from app.services.integrations.google_sheets_mirror import (
    enqueue_google_sheets_event_if_enabled,
)
from app.services.inventory.deduction import deduct_for_order
from app.services.pos.checkout_claims import (
    CheckoutClaimGrant,
    acquire_checkout_claim,
    authorize_checkout_claim_for_void,
    consume_checkout_claim,
    guard_checkout_relevant_mutation,
    release_checkout_claim,
    validate_checkout_claim,
)
from app.services.pos.retained_bill_corrections import (
    gaming_void_provenance,
    reject_gaming_void_financial_mutation,
    retained_bill_snapshot,
)
from app.services.pos.customer_identity import resolve_order_customer
from app.services.pos.loyalty_program import (
    LoadedLoyaltyProgram,
    checked_points_add,
    earned_gaming_points,
    load_loyalty_program,
    minor_to_points,
    require_expected_revision,
)
from app.services.pos.membership_benefits import (
    applied_benefits_for_order,
    consume_membership_benefits,
    reserve_membership_benefits,
)
from app.services.pos.refund_requests import (
    prepare_pos_refund_request,
    refunded_total as _refunded_total,
    unresolved_pos_refund_total as _unresolved_pos_refund_total,
    unresolved_membership_cash_refund_total as _unresolved_membership_cash_refund_total,
    unresolved_membership_refund_total_for_customer as _unresolved_membership_refund_total_for_customer,
)
from app.services.pos.order_validation import require_operational_order
from app.services.pos.points import (
    apply_refund_loyalty_adjustment,
    award_eligible_gaming_ranks,
    consume_points_redemption,
    points_redeemed_for_order,
    record_order_loyalty_settlement,
    reprice_existing_points_redemption,
    reserve_catalog_reward_redemption,
    reserve_points_redemption,
)
from app.services.pos.pricing import (
    InvoiceNumberService,
    LineRequest,
    ModifierSelection,
    OrderPricingService,
    _round_to_rupee,
    apply_manual_discount,
    apply_points_redemption,
    gaming_minutes_allowance_minor,
)
from app.services.pos.shift_capture import read_opening_capture
from app.services.pos.shift_validation import (
    require_open_operational_shift,
    require_operational_shift_scope,
    require_shift_opener,
)

log = get_logger(__name__)

router = APIRouter()

PosPaymentMethod = Literal["cash", "card", "upi", "qr", "wallet"]
_POS_PAYMENT_METHOD_ORDER: tuple[PosPaymentMethod, ...] = (
    "cash",
    "card",
    "upi",
    "qr",
    "wallet",
)
_KITCHEN_ITEM_TYPES = {"food", "drink", "dessert"}
_LEGACY_VOID_REASONS = {
    "Legacy cancellation - reason not recorded",
    "Legacy cancellation - actor and reason not recorded",
}
_KITCHEN_LINE_STATUS_BY_ORDER_STATE = {
    "received": "queued",
    "preparing": "cooking",
    "ready": "ready",
    "served": "served",
}


# ----------- schemas -----------
class OrderModifierSelectionCreate(BaseModel):
    """Untrusted client selection; names and prices are resolved server-side."""

    model_config = ConfigDict(extra="forbid")

    modifier_id: UUID
    qty: int = Field(default=1, strict=True, gt=0)


class OrderLineCreate(BaseModel):
    client_line_id: UUID | None = None
    menu_item_id: UUID
    variant_id: UUID | None = None
    qty: int = Field(gt=0)
    modifiers: list[OrderModifierSelectionCreate] | None = Field(
        default=None,
        max_length=100,
    )
    note: str | None = Field(default=None, max_length=500)


class OrderCreate(BaseModel):
    type: Literal["dine_in", "takeaway", "delivery", "session"]
    table_id: UUID | None = None
    shift_id: UUID
    lines: list[OrderLineCreate] = Field(min_length=1, max_length=100)
    delivery_via: Literal["inhouse", "zomato", "swiggy", "ubereats", "other_aggregator"] | None = (
        None
    )
    customer_name: str | None = Field(default=None, max_length=200)
    customer_phone: str | None = Field(default=None, max_length=20)
    customer_directory_revision: int | None = Field(
        default=None, ge=0, le=MAX_DIRECTORY_REVISION, strict=True
    )
    customer_directory_company_id: UUID | None = None
    customer_gstin: str | None = Field(default=None, max_length=15)
    customer_address: str | None = Field(default=None, max_length=500)
    customer_state_code: str | None = Field(default=None, pattern=r"^\d{2}$")
    place_of_supply_state_code: str | None = Field(default=None, pattern=r"^\d{2}$")
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("customer_name", "customer_phone")
    @classmethod
    def normalize_optional_customer_identity(cls, value: str | None) -> str | None:
        normalized = value.strip() if value else ""
        return normalized or None


class OrderLineRead(BaseModel):
    id: UUID
    client_line_id: UUID | None = None
    menu_item_id: UUID
    variant_id: UUID | None = None
    variant_snapshot: OrderVariantSnapshotRead | None = None
    modifiers: list[OrderModifierSnapshotRead] | None = None
    name: str
    sku: str
    hsn_or_sac: str
    qty: float
    unit_price_minor: int
    line_total_minor: int
    taxable_value_minor: int
    tax_rate: float
    cgst_minor: int
    sgst_minor: int
    igst_minor: int
    note: str | None = None
    kitchen_status: str
    kitchen_released_at: datetime | None = None
    kitchen_round_no: int | None = None
    voided_at: datetime | None = None
    voided_by: UUID | None = None
    void_reason: str | None = None
    kitchen_void_acknowledged_at: datetime | None = None
    kitchen_void_acknowledged_by: UUID | None = None


class GamingVoidProvenanceRead(BaseModel):
    original_receipt_id: UUID
    gaming_session_id: UUID
    financial_evidence_locked: bool = True
    mistake_correction_available: bool = False


class OrderRead(BaseModel):
    id: UUID
    invoice_no: str | None = None
    fiscal_year: str | None = None
    status: str
    type: str
    table_id: UUID | None = None
    source_label: str | None = None
    subtotal_minor: int
    discount_minor: int
    manual_discount_minor: int = 0
    points_redeemed_minor: int = 0
    points_redeemed: int = 0
    cgst_minor: int = 0
    sgst_minor: int = 0
    igst_minor: int = 0
    cess_minor: int = 0
    tax_minor: int
    round_off_minor: int = 0
    tip_minor: int = 0
    total_minor: int
    paid_minor: int = 0
    due_minor: int = 0
    free_gaming_minutes_applied: int = 0
    free_hookah_count_applied: int = 0
    delivery_via: str | None = None
    place_of_supply_state_code: str | None = None
    customer_name: str | None = None
    customer_phone: str | None = None
    customer_gstin: str | None = None
    customer_state_code: str | None = None
    opened_at: datetime
    closed_at: datetime | None = None
    invoice_issued_at: datetime | None = None
    held_at: datetime | None = None
    checkout_version: int = 1
    lines: list[OrderLineRead] = Field(default_factory=list)
    voided_lines: list[OrderLineRead] = Field(default_factory=list)
    gaming_void_provenance: GamingVoidProvenanceRead | None = None


class ReceiptBusinessRead(BaseModel):
    """Least-privilege business identity needed to render a POS receipt."""

    brand_name: str
    supplier_name: str
    branch_name: str
    address: str | None
    gstin: str | None
    gst_registration_type: str
    is_composition: bool
    fssai_license_no: str | None
    trade_license_no: str | None
    state_code: str | None
    timezone: str
    upi_vpa: str | None


def _receipt_business_read(company: Company, branch: Branch) -> ReceiptBusinessRead:
    """Project tenant settings onto the deliberately narrow receipt contract."""

    brand_name = company.name.strip()
    legal_name = (company.legal_name or "").strip()
    return ReceiptBusinessRead(
        brand_name=brand_name,
        supplier_name=legal_name or brand_name,
        branch_name=branch.name.strip(),
        address=branch.address,
        gstin=branch.branch_gstin or company.gstin,
        gst_registration_type=company.gst_registration_type,
        is_composition=company.is_composition,
        fssai_license_no=branch.fssai_license_no,
        trade_license_no=branch.trade_license_no,
        state_code=branch.state_code,
        timezone=branch.timezone or company.timezone,
        upi_vpa=company.upi_vpa,
    )


class CheckoutClaimRead(BaseModel):
    claim_id: UUID
    order_id: UUID
    claim_token: str
    expires_at: datetime
    server_time: datetime
    order_total_minor: int
    paid_minor: int
    due_minor: int
    order_version: int
    claimant_user_id: UUID
    terminal_id: UUID
    reused: bool


def _checkout_claim_read(grant: CheckoutClaimGrant) -> CheckoutClaimRead:
    claim = grant.claim
    return CheckoutClaimRead(
        claim_id=claim.id,
        order_id=claim.order_id,
        claim_token=grant.token,
        expires_at=claim.expires_at,
        server_time=datetime.now(UTC),
        order_total_minor=int(claim.order_total_minor),
        paid_minor=grant.paid_minor,
        due_minor=int(claim.due_minor),
        order_version=int(claim.order_version),
        claimant_user_id=claim.claimed_by_user_id,
        terminal_id=claim.terminal_id,
        reused=grant.reused,
    )


class PaymentCreate(BaseModel):
    method: PosPaymentMethod
    amount_minor: int = Field(gt=0)
    tendered_minor: int | None = Field(default=None, ge=0)
    ref_external: str | None = Field(default=None, max_length=200)
    expected_order_total_minor: int | None = Field(default=None, ge=0)
    expected_due_minor: int | None = Field(default=None, ge=0)
    # Voluntary tip collected alongside this payment. Additional money on top
    # of the bill — never folded into amount_minor and never part of the
    # exact-amount-due match in _validate_confirmed_payment_balance (that
    # check protects the bill itself from stale reads/split payments; the
    # tip is layered on afterward). See record_payment for how it is applied.
    tip_minor: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_tender_contract(self) -> PaymentCreate:
        """Keep physical tender facts unambiguous across every client.

        Cash must record what the customer actually handed over, including any
        tip. Non-cash rails have no cash tender/change concept and must not
        smuggle one into the receipt or drawer reconciliation.
        """
        collected_minor = self.amount_minor + self.tip_minor
        if self.method == "cash":
            if self.tendered_minor is None:
                raise ValueError("cash tendered amount is required")
            if self.tendered_minor < collected_minor:
                raise ValueError("cash tendered amount must cover the payment and tip")
        elif self.tendered_minor is not None:
            raise ValueError("cash tendered amount is only valid for cash payments")
        return self


class PaymentRead(BaseModel):
    """Authoritative settlement receipt returned by a successful payment."""

    id: UUID
    order_id: UUID
    shift_id: UUID
    method: PosPaymentMethod
    original_method: PosPaymentMethod | None = None
    original_tendered_minor: int | None = None
    original_change_minor: int | None = None
    tender_correction_id: UUID | None = None
    tender_correction_recorded_at: datetime | None = None
    # amount_minor is the total actually collected/banked (bill + tip), which
    # preserves the pre-existing API meaning. bill_amount_minor makes the split
    # explicit so receipt clients never add the tip twice.
    amount_minor: int
    bill_amount_minor: int
    tip_minor: int
    tendered_minor: int | None
    change_minor: int | None
    ref_external: str | None
    paid_at: datetime
    order_status: str
    invoice_no: str | None
    fiscal_year: str | None
    invoice_issued_at: datetime | None


class PaymentBundleLegCreate(BaseModel):
    """One immutable tender rail in an atomic split settlement."""

    model_config = ConfigDict(extra="forbid")

    method: PosPaymentMethod
    amount_minor: int = Field(gt=0, strict=True)
    tendered_minor: int | None = Field(default=None, ge=0, strict=True)
    ref_external: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def validate_tender_contract(self) -> PaymentBundleLegCreate:
        if self.method == "cash":
            if self.tendered_minor is None:
                raise ValueError("cash tendered amount is required")
            if self.tendered_minor < self.amount_minor:
                raise ValueError("cash tendered amount must cover the payment")
        elif self.tendered_minor is not None:
            raise ValueError("cash tendered amount is only valid for cash payments")
        return self


class PaymentBundleCreate(BaseModel):
    """A complete multi-rail settlement committed as one transaction."""

    model_config = ConfigDict(extra="forbid")

    payments: list[PaymentBundleLegCreate] = Field(min_length=2, max_length=5)
    expected_order_total_minor: int | None = Field(default=None, ge=0, strict=True)
    expected_due_minor: int | None = Field(default=None, ge=0, strict=True)

    @model_validator(mode="after")
    def validate_unique_payment_methods(self) -> PaymentBundleCreate:
        methods = [payment.method for payment in self.payments]
        if len(set(methods)) != len(methods):
            raise ValueError("payment methods must be unique within a bundle")
        return self


class PaymentBundleLegRead(BaseModel):
    id: UUID
    method: PosPaymentMethod
    original_method: PosPaymentMethod | None = None
    original_tendered_minor: int | None = None
    original_change_minor: int | None = None
    tender_correction_id: UUID | None = None
    tender_correction_recorded_at: datetime | None = None
    amount_minor: int
    tendered_minor: int | None
    change_minor: int | None
    ref_external: str | None
    paid_at: datetime


class PaymentBundleRead(BaseModel):
    """Authoritative receipt for one atomic multi-rail settlement."""

    order_id: UUID
    shift_id: UUID
    payments: list[PaymentBundleLegRead]
    total_amount_minor: int
    payment_breakdown_minor: dict[str, int]
    order_status: str
    invoice_no: str | None
    fiscal_year: str | None
    invoice_issued_at: datetime | None


class ReceiptLineHistoryRead(BaseModel):
    """Immutable sold-line snapshot; decimal values stay exact as strings."""

    id: UUID
    menu_item_id: UUID
    menu_item_name: str
    menu_item_type: str
    variant_id: UUID | None
    variant_snapshot: dict | None
    modifiers: list[dict]
    qty: str
    unit_price_minor: int
    line_total_minor: int
    discount_minor: int
    hsn_or_sac: str | None
    tax_rate: str
    taxable_value_minor: int
    cgst_minor: int
    sgst_minor: int
    igst_minor: int
    cess_minor: int
    note: str | None
    voided_at: datetime | None
    voided_by: UUID | None
    voided_by_name: str | None
    void_reason: str | None
    created_at: datetime
    updated_at: datetime


class ReceiptPaymentHistoryRead(BaseModel):
    id: UUID
    shift_id: UUID
    method: PosPaymentMethod
    original_method: PosPaymentMethod | None = None
    original_tendered_minor: int | None = None
    original_change_minor: int | None = None
    tender_correction_id: UUID | None = None
    tender_correction_recorded_at: datetime | None = None
    amount_minor: int
    tendered_minor: int | None
    change_minor: int | None
    reference: str | None
    paid_at: datetime
    recorded_by: UUID | None
    recorded_by_name: str | None
    created_at: datetime


class ReceiptRefundHistoryRead(BaseModel):
    """Immutable proof of money returned against the original receipt."""

    id: UUID
    request_id: UUID | None
    company_id: UUID | None
    branch_id: UUID | None
    terminal_id: UUID | None
    settlement_shift_id: UUID | None
    approved_by: UUID
    approved_by_name: str | None
    manager_override_user_id: UUID | None
    manager_override_user_name: str | None
    reason_code: str
    amount_minor: int
    mode: str
    settlement_method: PosPaymentMethod | None
    settled_at: datetime | None
    settled_by: UUID | None
    settled_by_name: str | None
    external_reference: str | None
    provider_settled_at: datetime | None
    client_occurred_at: datetime | None
    captured_time_reconciled: bool | None
    provider_evidence_reconciled: bool | None
    settlement_idempotency_key: str | None
    receipt_no: str | None
    receipt_fiscal_year: str | None
    receipt_issued_at: datetime | None
    customer_spend_reconciled: bool | None
    loyalty_reconciliation_state: str | None
    note: str | None
    created_at: datetime
    updated_at: datetime


class ReceiptGamingSessionHistoryRead(BaseModel):
    id: UUID
    station_id: UUID
    # Station labels are current display metadata. The immutable source link is
    # station_id; pre-0057 history cannot truthfully reconstruct old labels.
    station_code: str
    station_name: str
    station_type: str
    source_shift_id: UUID
    started_by: UUID
    started_by_name: str | None
    stopped_by: UUID | None
    stopped_by_name: str | None
    sent_to_pos_by: UUID | None
    sent_to_pos_by_name: str | None
    started_at: datetime
    stopped_at: datetime | None
    sent_to_pos_at: datetime | None
    billing_mode: str
    rate_per_hour_minor: int
    package_id: UUID | None
    package_price_minor_snapshot: int | None
    package_duration_minutes_snapshot: int | None
    package_variant_snapshot: str | None
    billing_revision: int
    package_amendment_id: UUID | None
    package_amended_at: datetime | None
    package_amended_by: UUID | None
    package_amended_by_name: str | None
    effective_package_id: UUID | None
    effective_package_price_minor_snapshot: int | None
    effective_package_duration_minutes_snapshot: int | None
    effective_package_variant_snapshot: str | None
    effective_package_station_type_snapshot: str | None
    effective_package_pricing_tier_snapshot: str | None
    extension_package_minor: int | None
    extension_controller_surcharge_minor: int | None
    booked_controller_surcharge_minor: int | None
    late_friend_charge_minor: int | None
    timer_minutes: int | None
    paused_minutes: int
    billable_minutes: int | None
    amount_minor: int | None
    created_at: datetime
    updated_at: datetime


class ReceiptCorrectionRead(BaseModel):
    id: UUID
    kind: Literal["payment_not_received_full_mistake"]
    amount_minor: int = Field(gt=0)
    accounting_at: datetime
    payout_minor: Literal[0] = 0
    label: Literal["Corrected — payment not received; no payout"]
    stock_restored: bool = False
    restored_movement_count: int = 0
    inventory_increase_minor: int = 0


class ReceiptHistoryRead(BaseModel):
    """Canonical receipt projection shared by web and native clients."""

    paid_bill_amendment: PaidBillReceiptSummary | None = None
    receipt_correction: ReceiptCorrectionRead | None = None
    corrected_minor: int = 0

    order_id: UUID
    company_id: UUID
    branch_id: UUID
    terminal_id: UUID
    shift_id: UUID
    shift_opened_by: UUID | None
    shift_opened_by_name: str | None
    shift_opened_at: datetime | None
    shift_closed_at: datetime | None
    opened_by: UUID
    opened_by_name: str | None
    invoice_no: str
    fiscal_year: str
    checkout_version: int
    status: str
    order_type: str
    table_id: UUID | None
    subtotal_minor: int
    discount_minor: int
    manual_discount_minor: int
    points_redeemed_minor: int
    cgst_minor: int
    sgst_minor: int
    igst_minor: int
    cess_minor: int
    tax_minor: int
    round_off_minor: int
    tip_minor: int
    total_minor: int
    paid_minor: int
    refunded_minor: int
    pending_refund_minor: int
    refundable_minor: int
    net_collected_minor: int
    customer_name: str | None
    customer_phone: str | None
    customer_gstin: str | None
    customer_address: str | None
    customer_state_code: str | None
    place_of_supply_state_code: str | None
    is_reverse_charge: bool
    irn: str | None
    irn_ack_no: str | None
    irn_acknowledged_at: datetime | None
    e_invoice_qr: str | None
    notes: str | None
    opened_at: datetime
    held_at: datetime | None
    closed_at: datetime
    invoice_issued_at: datetime
    created_at: datetime
    updated_at: datetime
    lines: list[ReceiptLineHistoryRead]
    payments: list[ReceiptPaymentHistoryRead]
    refunds: list[ReceiptRefundHistoryRead]
    gaming_sessions: list[ReceiptGamingSessionHistoryRead]


class ReceiptHistoryPage(BaseModel):
    date_filter_basis: str = "invoice_issued_at_in_shop_timezone"
    shop_timezone: str | None = None
    items: list[ReceiptHistoryRead]
    next_cursor: str | None
    has_more: bool


def _normalized_receipt_query(query: str | None) -> str | None:
    normalized = query.strip().casefold() if query is not None else ""
    return normalized or None


def _receipt_query_fingerprint(query: str) -> str:
    return hashlib.sha256(query.encode("utf-8")).hexdigest()[:24]


def _encode_receipt_cursor(
    invoice_issued_at: datetime,
    order_id: UUID,
    *,
    query: str | None = None,
    company_id: UUID | None = None,
    branch_id: UUID | None = None,
) -> str:
    values: list[str] = [invoice_issued_at.astimezone(UTC).isoformat(), str(order_id)]
    if query is not None:
        if company_id is None or branch_id is None:
            raise ValueError("scoped receipt search cursor requires company and branch")
        values.extend(
            [_receipt_query_fingerprint(query), str(company_id), str(branch_id)]
        )
    payload = json.dumps(
        values,
        separators=(",", ":"),
    ).encode("utf-8")
    return base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")


def _decode_receipt_cursor(
    cursor: str,
    *,
    query: str | None = None,
    company_id: UUID | None = None,
    branch_id: UUID | None = None,
) -> tuple[datetime, UUID]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        decoded = base64.b64decode(
            padded.encode("ascii"),
            altchars=b"-_",
            validate=True,
        )
        values = json.loads(decoded.decode("utf-8"))
        expected_size = 5 if query is not None else 2
        if not isinstance(values, list) or len(values) != expected_size:
            raise ValueError("invalid cursor shape")
        if query is not None:
            if company_id is None or branch_id is None:
                raise ValueError("cursor scope is missing")
            if values[2] != _receipt_query_fingerprint(query):
                raise ValueError("cursor query does not match")
            if values[3] != str(company_id) or values[4] != str(branch_id):
                raise ValueError("cursor scope does not match")
        issued_at = datetime.fromisoformat(str(values[0]).replace("Z", "+00:00"))
        if issued_at.tzinfo is None:
            raise ValueError("cursor timestamp has no timezone")
        return issued_at.astimezone(UTC), UUID(str(values[1]))
    except (binascii.Error, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise BusinessRuleError(
            "Receipt history cursor is invalid. Refresh receipt history and try again."
        ) from exc


def _exact_decimal_text(value: object) -> str:
    return format(Decimal(str(value)), "f")


async def _receipt_history_reads(
    session,
    *,
    orders: list[Order],
    company_id: UUID,
    branch_id: UUID,
) -> list[ReceiptHistoryRead]:
    if not orders:
        return []

    order_ids = [order.id for order in orders]
    from app.models import PaidBillAmendmentIntent
    from app.services.pos.paid_bill_projection import paid_bill_states
    amended_ids = list(await session.scalars(select(PaidBillAmendmentIntent.order_id).where(
        PaidBillAmendmentIntent.company_id == company_id,
        PaidBillAmendmentIntent.order_id.in_(order_ids),
    ).distinct()))
    paid_bill_metadata = await paid_bill_states(session, company_id=company_id, order_ids=amended_ids)
    line_rows = (
        (
            await session.execute(
                select(OrderLine)
                .where(OrderLine.order_id.in_(order_ids))
                .order_by(OrderLine.order_id, OrderLine.created_at, OrderLine.id)
            )
        )
        .scalars()
        .all()
    )
    payment_rows = (
        (
            await session.execute(
                select(Payment)
                .where(Payment.order_id.in_(order_ids))
                .order_by(Payment.order_id, Payment.paid_at, Payment.id)
            )
        )
        .scalars()
        .all()
    )
    tender_corrections = await corrections_for_payments(session, [p.id for p in payment_rows])
    # A settlement moves money from an unresolved request into Refund. Reading
    # those tables in separate READ COMMITTED statements can observe the row
    # after it left the first projection but before it entered the second one,
    # briefly overstating the refundable balance. Return settled rows and the
    # correlated unresolved total in one PostgreSQL statement/snapshot.
    reservation_refund = aliased(Refund)
    pending_refund_minor = (
        select(func.coalesce(func.sum(PosRefundRequest.amount_minor), 0))
        .select_from(PosRefundRequest)
        .outerjoin(
            reservation_refund,
            reservation_refund.request_id == PosRefundRequest.id,
        )
        .outerjoin(
            PosRefundWithdrawal,
            PosRefundWithdrawal.refund_request_id == PosRefundRequest.id,
        )
        .where(
            PosRefundRequest.order_id == Order.id,
            PosRefundRequest.company_id == company_id,
            PosRefundRequest.branch_id == branch_id,
            reservation_refund.id.is_(None),
            PosRefundWithdrawal.id.is_(None),
        )
        .correlate(Order)
        .scalar_subquery()
    )
    refund_projection_rows = (
        await session.execute(
            select(
                Order.id,
                Refund,
                pending_refund_minor.label("pending_refund_minor"),
            )
            .outerjoin(Refund, Refund.order_id == Order.id)
            .where(Order.id.in_(order_ids))
            .order_by(
                Order.id,
                Refund.settled_at.nulls_last(),
                Refund.created_at,
                Refund.id,
            )
        )
    ).all()
    refund_rows: list[Refund] = []
    reserved_by_order: dict[UUID, int] = {}
    for order_id, refund, reserved_minor in refund_projection_rows:
        reserved_by_order[order_id] = int(reserved_minor or 0)
        if refund is not None:
            refund_rows.append(refund)
    gaming_rows = (
        await session.execute(
            select(GamingSession, Station)
            .join(Station, Station.id == GamingSession.station_id)
            .where(
                GamingSession.order_id.in_(order_ids),
                GamingSession.company_id == company_id,
                Station.company_id == company_id,
                Station.branch_id == branch_id,
            )
            .order_by(GamingSession.order_id, GamingSession.start_at, GamingSession.id)
        )
    ).all()
    gaming_session_ids = [gaming_session.id for gaming_session, _station in gaming_rows]
    amendment_rows = (
        (
            await session.execute(
                select(GamingSessionPackageAmendment).where(
                    GamingSessionPackageAmendment.company_id == company_id,
                    GamingSessionPackageAmendment.gaming_session_id.in_(
                        gaming_session_ids
                    ),
                )
            )
        )
        .scalars()
        .all()
        if gaming_session_ids
        else []
    )
    amendments_by_session = {
        amendment.gaming_session_id: amendment for amendment in amendment_rows
    }
    extension_rows = (
        (
            await session.execute(
                select(GamingSessionExtension).where(
                    GamingSessionExtension.company_id == company_id,
                    GamingSessionExtension.gaming_session_id.in_(gaming_session_ids),
                )
            )
        ).scalars().all()
        if gaming_session_ids
        else []
    )
    extensions_by_session: dict[UUID, list[GamingSessionExtension]] = {}
    for extension in extension_rows:
        extensions_by_session.setdefault(extension.gaming_session_id, []).append(extension)
    settlement_rows = (
        (
            await session.execute(
                select(GamingParticipantSettlement).where(
                    GamingParticipantSettlement.company_id == company_id,
                    GamingParticipantSettlement.gaming_session_id.in_(gaming_session_ids),
                )
            )
        ).scalars().all()
        if gaming_session_ids
        else []
    )
    settlements_by_session = {
        settlement.gaming_session_id: settlement for settlement in settlement_rows
    }
    shift_ids = {order.shift_id for order in orders}
    shifts = (
        (
            await session.execute(
                select(Shift).where(
                    Shift.id.in_(shift_ids),
                    Shift.company_id == company_id,
                    Shift.branch_id == branch_id,
                )
            )
        )
        .scalars()
        .all()
    )
    shifts_by_id = {shift.id: shift for shift in shifts}

    actor_ids: set[UUID] = {order.opened_by for order in orders}
    actor_ids.update(shift.opened_by for shift in shifts)
    actor_ids.update(line.voided_by for line in line_rows if line.voided_by is not None)
    actor_ids.update(
        payment.recorded_by for payment in payment_rows if payment.recorded_by is not None
    )
    actor_ids.update(refund.approved_by for refund in refund_rows)
    actor_ids.update(
        refund.manager_override_user_id
        for refund in refund_rows
        if refund.manager_override_user_id is not None
    )
    actor_ids.update(refund.settled_by for refund in refund_rows if refund.settled_by is not None)
    for gaming_session, _station in gaming_rows:
        actor_ids.add(gaming_session.opened_by)
        if gaming_session.stopped_by is not None:
            actor_ids.add(gaming_session.stopped_by)
        if gaming_session.sent_to_pos_by is not None:
            actor_ids.add(gaming_session.sent_to_pos_by)
    actor_ids.update(amendment.amended_by for amendment in amendment_rows)
    actor_names = dict(
        (
            await session.execute(
                select(User.id, User.name).where(
                    User.id.in_(actor_ids),
                    User.company_id == company_id,
                )
            )
        ).all()
    )

    lines_by_order: dict[UUID, list[OrderLine]] = {}
    for line in line_rows:
        lines_by_order.setdefault(line.order_id, []).append(line)
    payments_by_order: dict[UUID, list[Payment]] = {}
    for payment in payment_rows:
        payments_by_order.setdefault(payment.order_id, []).append(payment)
    refunds_by_order: dict[UUID, list[Refund]] = {}
    for refund in refund_rows:
        refunds_by_order.setdefault(refund.order_id, []).append(refund)
    gaming_by_order: dict[UUID, list[tuple[GamingSession, Station]]] = {}
    for gaming_session, station in gaming_rows:
        assert gaming_session.order_id is not None
        gaming_by_order.setdefault(gaming_session.order_id, []).append((gaming_session, station))

    def gaming_history_read(
        gaming_session: GamingSession,
        station: Station,
    ) -> ReceiptGamingSessionHistoryRead:
        amendment = amendments_by_session.get(gaming_session.id)
        extensions = extensions_by_session.get(gaming_session.id, [])
        settlement = settlements_by_session.get(gaming_session.id)
        effective_package_price = (
            int(amendment.target_package_price_minor)
            if amendment is not None
            else (
                int(gaming_session.package_price_minor_snapshot)
                if gaming_session.package_price_minor_snapshot is not None
                else None
            )
        )
        effective_package_duration = (
            int(amendment.target_package_duration_minutes)
            if amendment is not None
            else gaming_session.package_duration_minutes_snapshot
        )
        extension_package_minor = sum(int(row.package_price_minor) for row in extensions)
        extension_controller_minor = sum(
            int(row.controller_surcharge_minor) for row in extensions
        )
        booked_controller_minor: int | None = None
        extensions_are_complete = bool(extensions) or (
            effective_package_duration is not None
            and gaming_session.timer_minutes == effective_package_duration
        )
        finalized_base_amount: int | None = None
        if settlement is not None:
            finalized_base_amount = int(settlement.base_amount_minor)
        elif (
            int(getattr(gaming_session, "participant_revision", 0) or 0) == 0
            and gaming_session.status == "ended"
            and gaming_session.amount_minor is not None
            and int(gaming_session.extra_controllers or 0) > 0
        ):
            # A revision-zero session has no late-player ledger to add at Stop,
            # so its finalized amount is the immutable package base. This
            # covers ordinary three/four-controller bookings which correctly
            # have no participant settlement row. Require the captured
            # extra-controller count so opaque legacy residuals stay unknown.
            finalized_base_amount = int(gaming_session.amount_minor)
        if (
            finalized_base_amount is not None
            and effective_package_price is not None
            and extensions_are_complete
        ):
            candidate = (
                finalized_base_amount
                - effective_package_price
                - extension_package_minor
                - extension_controller_minor
            )
            if candidate >= 0:
                booked_controller_minor = candidate
        return ReceiptGamingSessionHistoryRead(
            id=gaming_session.id,
            station_id=gaming_session.station_id,
            station_code=station.code,
            station_name=station.name,
            station_type=station.type,
            source_shift_id=gaming_session.shift_id,
            started_by=gaming_session.opened_by,
            started_by_name=actor_names.get(gaming_session.opened_by),
            stopped_by=gaming_session.stopped_by,
            stopped_by_name=(
                actor_names.get(gaming_session.stopped_by)
                if gaming_session.stopped_by is not None
                else None
            ),
            sent_to_pos_by=gaming_session.sent_to_pos_by,
            sent_to_pos_by_name=(
                actor_names.get(gaming_session.sent_to_pos_by)
                if gaming_session.sent_to_pos_by is not None
                else None
            ),
            started_at=gaming_session.start_at,
            stopped_at=gaming_session.end_at,
            sent_to_pos_at=gaming_session.sent_to_pos_at,
            billing_mode=gaming_session.billing_mode,
            rate_per_hour_minor=int(gaming_session.rate_per_hour_minor),
            package_id=gaming_session.package_id,
            package_price_minor_snapshot=(
                int(gaming_session.package_price_minor_snapshot)
                if gaming_session.package_price_minor_snapshot is not None
                else None
            ),
            package_duration_minutes_snapshot=(
                int(gaming_session.package_duration_minutes_snapshot)
                if gaming_session.package_duration_minutes_snapshot is not None
                else None
            ),
            package_variant_snapshot=gaming_session.package_variant_snapshot,
            billing_revision=int(gaming_session.billing_revision or 0),
            package_amendment_id=amendment.id if amendment is not None else None,
            package_amended_at=(amendment.occurred_at if amendment is not None else None),
            package_amended_by=(amendment.amended_by if amendment is not None else None),
            package_amended_by_name=(
                actor_names.get(amendment.amended_by) if amendment is not None else None
            ),
            effective_package_id=(
                amendment.target_package_id
                if amendment is not None
                else gaming_session.package_id
            ),
            effective_package_price_minor_snapshot=effective_package_price,
            effective_package_duration_minutes_snapshot=(
                effective_package_duration
            ),
            effective_package_variant_snapshot=(
                amendment.target_package_variant
                if amendment is not None
                else gaming_session.package_variant_snapshot
            ),
            effective_package_station_type_snapshot=(
                amendment.target_package_station_type
                if amendment is not None
                else gaming_session.package_station_type_snapshot
            ),
            effective_package_pricing_tier_snapshot=(
                amendment.target_package_pricing_tier
                if amendment is not None
                else gaming_session.package_pricing_tier_snapshot
            ),
            extension_package_minor=(
                extension_package_minor if extensions_are_complete else None
            ),
            extension_controller_surcharge_minor=(
                extension_controller_minor if extensions_are_complete else None
            ),
            booked_controller_surcharge_minor=booked_controller_minor,
            late_friend_charge_minor=(
                int(settlement.guest_charge_minor) if settlement is not None else None
            ),
            timer_minutes=gaming_session.timer_minutes,
            paused_minutes=int(gaming_session.paused_minutes or 0),
            billable_minutes=gaming_session.billable_minutes,
            amount_minor=(
                int(gaming_session.amount_minor)
                if gaming_session.amount_minor is not None
                else None
            ),
            created_at=gaming_session.created_at,
            updated_at=gaming_session.updated_at,
        )

    results: list[ReceiptHistoryRead] = []
    receipt_corrections = await corrections_for_orders(
        session, company_id=company_id, order_ids=order_ids,
    )
    for order in orders:
        if (
            order.invoice_no is None
            or order.fiscal_year is None
            or order.invoice_issued_at is None
            or order.closed_at is None
        ):
            # The selecting query excludes this state. Keep this guard so a
            # future caller cannot accidentally publish a guessed receipt.
            raise BusinessRuleError(
                "A finalized order is missing immutable invoice identity. "
                "Ask a protected owner to reconcile it before opening its receipt."
            )
        shift = shifts_by_id.get(order.shift_id)
        order_payments = payments_by_order.get(order.id, [])
        order_refunds = refunds_by_order.get(order.id, [])
        paid_minor = sum(int(payment.amount_minor) for payment in order_payments)
        refunded_minor = sum(int(refund.amount_minor) for refund in order_refunds)
        pending_refund_minor = int(reserved_by_order.get(order.id, 0))
        no_value = receipt_corrections.get(order.id)
        corrected_minor = no_value.amount_minor if no_value else 0
        results.append(
            ReceiptHistoryRead(
                paid_bill_amendment=(
                    {key: paid_bill_metadata[order.id][key] for key in PaidBillReceiptSummary.model_fields}
                    if order.id in paid_bill_metadata else None
                ),
                receipt_correction=correction_metadata(no_value) if no_value else None,
                corrected_minor=corrected_minor,
                order_id=order.id,
                company_id=order.company_id,
                branch_id=order.branch_id,
                terminal_id=order.terminal_id,
                shift_id=order.shift_id,
                shift_opened_by=shift.opened_by if shift else None,
                shift_opened_by_name=(actor_names.get(shift.opened_by) if shift else None),
                shift_opened_at=shift.opened_at if shift else None,
                shift_closed_at=shift.closed_at if shift else None,
                opened_by=order.opened_by,
                opened_by_name=actor_names.get(order.opened_by),
                invoice_no=order.invoice_no,
                fiscal_year=order.fiscal_year,
                checkout_version=max(1, int(order.checkout_version or 1)),
                status=order.status,
                order_type=order.type,
                table_id=order.table_id,
                subtotal_minor=int(order.subtotal_minor or 0),
                discount_minor=int(order.discount_minor or 0),
                manual_discount_minor=int(order.manual_discount_minor or 0),
                points_redeemed_minor=int(order.points_redeemed_minor or 0),
                cgst_minor=int(order.cgst_minor or 0),
                sgst_minor=int(order.sgst_minor or 0),
                igst_minor=int(order.igst_minor or 0),
                cess_minor=int(order.cess_minor or 0),
                tax_minor=int(order.tax_minor or 0),
                round_off_minor=int(order.round_off_minor or 0),
                tip_minor=int(order.tip_minor or 0),
                total_minor=int(order.total_minor or 0),
                paid_minor=paid_minor,
                refunded_minor=refunded_minor,
                pending_refund_minor=pending_refund_minor,
                refundable_minor=max(
                    0, paid_minor - refunded_minor - pending_refund_minor - corrected_minor,
                ),
                net_collected_minor=paid_minor - refunded_minor - corrected_minor,
                customer_name=order.customer_name,
                customer_phone=order.customer_phone,
                customer_gstin=order.customer_gstin,
                customer_address=order.customer_address,
                customer_state_code=order.customer_state_code,
                place_of_supply_state_code=order.place_of_supply_state_code,
                is_reverse_charge=bool(order.is_reverse_charge),
                irn=order.irn,
                irn_ack_no=order.irn_ack_no,
                irn_acknowledged_at=order.irn_acknowledged_at,
                e_invoice_qr=order.e_invoice_qr,
                notes=order.notes,
                opened_at=order.opened_at,
                held_at=order.held_at,
                closed_at=order.closed_at,
                invoice_issued_at=order.invoice_issued_at,
                created_at=order.created_at,
                updated_at=order.updated_at,
                lines=[
                    ReceiptLineHistoryRead(
                        id=line.id,
                        menu_item_id=line.menu_item_id,
                        menu_item_name=line.menu_item_name_snapshot,
                        menu_item_type=line.menu_item_type_snapshot,
                        variant_id=line.variant_id,
                        variant_snapshot=line.variant_snapshot,
                        modifiers=list(line.modifiers or []),
                        qty=_exact_decimal_text(line.qty),
                        unit_price_minor=int(line.unit_price_minor),
                        line_total_minor=int(line.line_total_minor),
                        discount_minor=int(line.discount_minor or 0),
                        hsn_or_sac=line.hsn_or_sac,
                        tax_rate=_exact_decimal_text(line.tax_rate),
                        taxable_value_minor=int(line.taxable_value_minor or 0),
                        cgst_minor=int(line.cgst_minor or 0),
                        sgst_minor=int(line.sgst_minor or 0),
                        igst_minor=int(line.igst_minor or 0),
                        cess_minor=int(line.cess_minor or 0),
                        note=line.note,
                        voided_at=line.voided_at,
                        voided_by=line.voided_by,
                        voided_by_name=(
                            actor_names.get(line.voided_by) if line.voided_by is not None else None
                        ),
                        void_reason=line.void_reason,
                        created_at=line.created_at,
                        updated_at=line.updated_at,
                    )
                    for line in lines_by_order.get(order.id, [])
                ],
                payments=[
                    ReceiptPaymentHistoryRead(
                        id=payment.id,
                        shift_id=payment.shift_id,
                        method=tender_corrections[payment.id].effective_method if payment.id in tender_corrections else payment.method,
                        original_method=payment.method,
                        original_tendered_minor=payment.tendered_minor,
                        original_change_minor=payment.change_minor,
                        tender_correction_id=tender_corrections[payment.id].id if payment.id in tender_corrections else None,
                        tender_correction_recorded_at=tender_corrections[payment.id].recorded_at if payment.id in tender_corrections else None,
                        amount_minor=int(payment.amount_minor),
                        tendered_minor=(
                            int(payment.tendered_minor)
                            if payment.tendered_minor is not None and payment.id not in tender_corrections
                            else None
                        ),
                        change_minor=(
                            int(payment.change_minor) if payment.change_minor is not None and payment.id not in tender_corrections else None
                        ),
                        reference=payment.ref_external,
                        paid_at=payment.paid_at,
                        recorded_by=payment.recorded_by,
                        recorded_by_name=(
                            actor_names.get(payment.recorded_by)
                            if payment.recorded_by is not None
                            else None
                        ),
                        created_at=payment.created_at,
                    )
                    for payment in order_payments
                ],
                refunds=[
                    ReceiptRefundHistoryRead(
                        id=refund.id,
                        request_id=refund.request_id,
                        company_id=refund.company_id,
                        branch_id=refund.branch_id,
                        terminal_id=refund.terminal_id,
                        settlement_shift_id=refund.settlement_shift_id,
                        approved_by=refund.approved_by,
                        approved_by_name=actor_names.get(refund.approved_by),
                        manager_override_user_id=refund.manager_override_user_id,
                        manager_override_user_name=(
                            actor_names.get(refund.manager_override_user_id)
                            if refund.manager_override_user_id is not None
                            else None
                        ),
                        reason_code=refund.reason_code,
                        amount_minor=int(refund.amount_minor),
                        mode=refund.mode,
                        settlement_method=refund.settlement_method,
                        settled_at=refund.settled_at,
                        settled_by=refund.settled_by,
                        settled_by_name=(
                            actor_names.get(refund.settled_by)
                            if refund.settled_by is not None
                            else None
                        ),
                        external_reference=refund.external_reference,
                        provider_settled_at=refund.provider_settled_at,
                        client_occurred_at=refund.client_occurred_at,
                        captured_time_reconciled=refund.captured_time_reconciled,
                        provider_evidence_reconciled=(refund.provider_evidence_reconciled),
                        settlement_idempotency_key=(refund.settlement_idempotency_key),
                        receipt_no=refund.receipt_no,
                        receipt_fiscal_year=refund.receipt_fiscal_year,
                        receipt_issued_at=refund.receipt_issued_at,
                        customer_spend_reconciled=refund.customer_spend_reconciled,
                        loyalty_reconciliation_state=(refund.loyalty_reconciliation_state),
                        note=refund.note,
                        created_at=refund.created_at,
                        updated_at=refund.updated_at,
                    )
                    for refund in order_refunds
                ],
                gaming_sessions=[
                    gaming_history_read(gaming_session, station)
                    for gaming_session, station in gaming_by_order.get(order.id, [])
                ],
            )
        )
    return results


async def _effective_payment_response(session, response):
    corrections = await corrections_for_payments(session, [response.id])
    correction = corrections.get(response.id)
    if correction is None:
        return response
    return response.model_copy(update={"method": correction.effective_method,
        "original_method": correction.original_method,
        "original_tendered_minor": correction.original_tendered_minor,
        "original_change_minor": correction.original_change_minor,
        "tendered_minor": None, "change_minor": None,
        "tender_correction_id": correction.id,
        "tender_correction_recorded_at": correction.recorded_at})


async def _payment_read_from_stored_response(
    session,
    *,
    body: dict,
    order_id: UUID,
) -> PaymentRead:
    """Read both current and pre-receipt-grade idempotency responses safely.

    A payment response can outlive an application deployment. Releases before
    ``PaymentRead`` stored only the payment id, collected amount, tip and
    invoice identity. Replaying one of those keys must still return the
    already-recorded payment rather than fail in a way that tempts a cashier
    to submit a new key. Only that exact legacy shape is reconstructed, using
    the immutable Payment row for every missing settlement fact; other invalid
    stored bodies remain errors instead of being guessed at.
    """
    try:
        return await _effective_payment_response(session, PaymentRead.model_validate(body))
    except ValidationError as validation_error:
        legacy_fields = {
            "id",
            "amount_minor",
            "tip_minor",
            "order_status",
            "invoice_no",
            "fiscal_year",
            "invoice_issued_at",
        }
        if set(body) != legacy_fields:
            raise validation_error

        try:
            payment_id = UUID(str(body["id"]))
            legacy_amount_minor = int(body["amount_minor"])
            legacy_tip_minor = int(body["tip_minor"])
        except (TypeError, ValueError) as exc:
            raise BusinessRuleError(
                "Payment is already recorded, but its saved receipt is invalid. "
                "Do not collect payment again; ask a protected owner to reconcile it."
            ) from exc

        payment = (
            await session.execute(
                select(Payment).where(
                    Payment.id == payment_id,
                    Payment.order_id == order_id,
                )
            )
        ).scalar_one_or_none()
        if (
            payment is None
            or legacy_amount_minor != payment.amount_minor
            or legacy_tip_minor < 0
            or legacy_tip_minor > payment.amount_minor
        ):
            raise BusinessRuleError(
                "Payment is already recorded, but its saved receipt cannot be "
                "reconstructed. Do not collect payment again; ask a protected "
                "owner to reconcile it."
            )

        return await _effective_payment_response(session, PaymentRead(
            id=payment.id,
            order_id=payment.order_id,
            shift_id=payment.shift_id,
            method=payment.method,
            amount_minor=payment.amount_minor,
            bill_amount_minor=payment.amount_minor - legacy_tip_minor,
            tip_minor=legacy_tip_minor,
            tendered_minor=payment.tendered_minor,
            change_minor=payment.change_minor,
            ref_external=payment.ref_external,
            paid_at=payment.paid_at,
            order_status=str(body["order_status"]),
            invoice_no=body["invoice_no"],
            fiscal_year=body["fiscal_year"],
            invoice_issued_at=body["invoice_issued_at"],
        ))


class OrderCustomerUpdate(BaseModel):
    customer_name: str | None = Field(default=None, max_length=200)
    customer_phone: str | None = Field(default=None, max_length=20)
    expected_checkout_version: int | None = Field(default=None, ge=1)
    customer_directory_revision: int | None = Field(
        default=None, ge=0, le=MAX_DIRECTORY_REVISION, strict=True
    )
    customer_directory_company_id: UUID | None = None

    @field_validator("customer_name", "customer_phone")
    @classmethod
    def normalize_optional_customer_identity(cls, value: str | None) -> str | None:
        normalized = value.strip() if value else ""
        return normalized or None


class OrderDiscountUpdate(BaseModel):
    # Absolute set, not an increment — re-sending the same value is a no-op,
    # and a cashier who changes their mind sends the new total, not a delta.
    manual_discount_minor: int = Field(ge=0)
    expected_checkout_version: int | None = Field(default=None, ge=1)


class OrderPointsRedemptionUpdate(BaseModel):
    # Absolute set of how many points the customer wants to spend on this
    # bill, not an increment. Requires a customer already attached to the
    # order (points belong to a specific phone number's balance).
    points: int = Field(ge=0)
    expected_checkout_version: int | None = Field(default=None, ge=1)
    expected_program_revision: int | None = Field(default=None, ge=0, strict=True)


class RefundCreate(BaseModel):
    """Deprecated one-call refund contract retained only for a clear error."""

    reason_code: str = Field(min_length=1, max_length=50)
    amount_minor: int = Field(gt=0)
    mode: Literal["cash", "original", "credit_note"] = "original"
    manager_override_user_id: UUID | None = None
    note: str | None = Field(default=None, max_length=500)


class PosRefundRequestCreate(BaseModel):
    order_id: UUID
    shift_id: UUID
    reason_code: str = Field(min_length=1, max_length=50)
    amount_minor: int = Field(gt=0)
    expected_paid_minor: int = Field(ge=0)
    expected_refundable_minor: int = Field(ge=0)
    mode: Literal["cash", "original"] = "original"
    manager_override_user_id: UUID | None = None
    client_action_id: str = Field(min_length=8, max_length=160)
    external_reference: str | None = Field(default=None, max_length=200)
    provider_settled_at: datetime | None = None
    note: str | None = Field(default=None, max_length=500)


class PosRefundHandoffRequest(BaseModel):
    shift_id: UUID
    expected_amount_minor: int = Field(gt=0)
    ready_to_handover: bool


class PosRefundCashSettlementRequest(BaseModel):
    shift_id: UUID
    expected_amount_minor: int = Field(gt=0)
    cash_handed_over: bool
    settled_at: datetime


class PosRefundProviderSettlementRequest(BaseModel):
    shift_id: UUID
    expected_amount_minor: int = Field(gt=0)
    provider_completed: bool
    external_reference: str = Field(min_length=1, max_length=200)
    provider_settled_at: datetime


class PosRefundProviderPayoutStartRequest(BaseModel):
    shift_id: UUID
    expected_amount_minor: int = Field(gt=0)
    ready_to_start_provider_payout: bool


class PosRefundWithdrawalRequest(BaseModel):
    shift_id: UUID
    expected_amount_minor: int = Field(gt=0)
    cash_not_handed_over: bool
    reason: str = Field(min_length=3, max_length=500)
    withdrawn_at: datetime


class PosRefundProviderWithdrawalRequest(BaseModel):
    shift_id: UUID
    expected_amount_minor: int = Field(gt=0)
    provider_not_completed: bool
    reason: str = Field(min_length=3, max_length=500)
    withdrawn_at: datetime


class PosRefundCashHandoffResolutionRequest(BaseModel):
    shift_id: UUID
    expected_amount_minor: int = Field(gt=0)
    cash_not_handed_over: bool
    drawer_unchanged: bool
    reason: str = Field(min_length=3, max_length=500)
    resolved_at: datetime


class PosRefundProviderPayoutResolutionRequest(BaseModel):
    shift_id: UUID
    expected_amount_minor: int = Field(gt=0)
    provider_not_completed: bool
    provider_status: Literal["no_matching_transaction", "provider_declined", "provider_reversed"]
    verification_reference: str = Field(min_length=3, max_length=200)
    provider_checked_at: datetime
    reason: str = Field(min_length=3, max_length=500)


class PosRefundAccountingFinalizationRequest(BaseModel):
    """Safe post-completion step; it never represents a new money movement."""

    shift_id: UUID
    expected_amount_minor: int = Field(gt=0)


class PosRefundRequestRead(BaseModel):
    id: UUID
    order_id: UUID
    shift_id: UUID
    branch_id: UUID
    terminal_id: UUID
    amount_minor: int
    reason_code: str
    mode: str
    settlement_method: str
    status: Literal[
        "accepted_cash_due",
        "accepted_provider_due",
        "cash_handoff_in_progress",
        "cash_handed_over_pending_accounting",
        "provider_payout_in_progress",
        "provider_completed_pending_accounting",
        "settled",
        "withdrawn",
    ]
    accepted_at: datetime
    # Optional only for replaying a pre-0036 cached idempotency response. New
    # server reads always populate the authoritative actor.
    accepted_by: UUID | None = None
    accepted_by_name: str | None = None
    handoff_started_at: datetime | None = None
    handoff_started_by: UUID | None = None
    handoff_started_by_name: str | None = None
    cash_handed_over_at: datetime | None = None
    cash_handed_over_recorded_at: datetime | None = None
    cash_handed_over_by: UUID | None = None
    cash_handed_over_by_name: str | None = None
    provider_payout_started_at: datetime | None = None
    provider_payout_started_by: UUID | None = None
    provider_payout_started_by_name: str | None = None
    provider_completed_at: datetime | None = None
    provider_completion_recorded_at: datetime | None = None
    provider_completed_by: UUID | None = None
    provider_completed_by_name: str | None = None
    settled_at: datetime | None = None
    settled_by: UUID | None = None
    settled_by_name: str | None = None
    client_occurred_at: datetime | None = None
    captured_time_reconciled: bool | None = None
    provider_evidence_reconciled: bool | None = None
    withdrawn_at: datetime | None = None
    withdrawn_by: UUID | None = None
    withdrawn_by_name: str | None = None
    provider_verification_status: str | None = None
    provider_verification_reference: str | None = None
    provider_verified_at: datetime | None = None
    external_reference: str | None = None
    receipt_no: str | None = None
    refund_id: UUID | None = None
    client_action_id: str
    customer_spend_reconciled: bool | None = None
    loyalty_reconciliation_state: (
        Literal[
            "not_applicable",
            "applied",
            "legacy_redemption_restored",
            "legacy_unknown",
        ]
        | None
    ) = None
    note: str | None = None


class PosRefundEvidenceReconciliationCreate(BaseModel):
    refund_id: UUID
    evidence_kind: Literal["provider_reference", "captured_time"]
    proof_reference: str = Field(min_length=3, max_length=200)
    reason: str = Field(min_length=3, max_length=500)


class PosRefundEvidenceReconciliationRead(BaseModel):
    id: UUID
    refund_id: UUID
    evidence_kind: Literal["provider_reference", "captured_time"]
    proof_reference: str
    reason: str
    reconciled_at: datetime
    reconciled_by: UUID
    reconciled_by_name: str | None = None


class PendingPosRefundEvidenceRead(BaseModel):
    refund_id: UUID
    request_id: UUID
    order_id: UUID
    evidence_kind: Literal["provider_reference", "captured_time"]
    amount_minor: int
    settlement_method: str
    settled_at: datetime
    external_reference: str | None = None
    client_occurred_at: datetime | None = None


class CustomerSpendReconciliationCreate(BaseModel):
    customer_id: UUID
    pos_refund_id: UUID | None = None
    membership_refund_settlement_id: UUID | None = None
    expected_current_total_spent_minor: int = Field(ge=0)
    reason: str = Field(min_length=3, max_length=500)


class CustomerSpendReconciliationRead(BaseModel):
    id: UUID
    customer_id: UUID
    customer_name: str | None = None
    pos_refund_id: UUID | None = None
    membership_refund_settlement_id: UUID | None = None
    source_reconciliation_state: Literal["unreconciled", "legacy_unknown"]
    source_amount_minor: int
    before_total_spent_minor: int
    after_total_spent_minor: int
    adjustment_minor: int
    pos_gross_minor: int
    membership_gross_minor: int
    pos_refunds_minor: int
    membership_refunds_minor: int
    reason: str
    reconciled_at: datetime
    reconciled_by: UUID


class PendingCustomerSpendReconciliationRead(BaseModel):
    source_type: Literal["pos_refund", "membership_refund"]
    source_id: UUID
    order_id: UUID | None = None
    customer_id: UUID
    customer_name: str | None = None
    current_total_spent_minor: int
    amount_minor: int
    settled_at: datetime
    reconciliation_state: Literal["unreconciled", "legacy_unknown"]
    refund_reason_code: str | None = None


class ShiftOpenRequest(BaseModel):
    opening_float_minor: int = Field(default=0, ge=0)


_SHIFT_OPENING_PROTOCOL_REVISION = 1
_ANDROID_SHIFT_OPEN_KEY_PREFIX = "shift-open:"
_ANDROID_SHIFT_CLOSE_KEY_PREFIX = "shift-close:"
_INSTALLATION_ID_HEADER = "X-Installation-Id"


def _canonical_installation_id(request: Request | None) -> UUID | None:
    """Read the app's random installation UUID without treating it as auth.

    The UUID is a stable device-installation discriminator, not a hardware ID
    or bearer credential. Authorization, company, branch and terminal checks
    still run independently. Rejecting non-canonical values avoids storing two
    textual representations for the same installation.
    """
    if request is None:
        return None
    raw = request.headers.get(_INSTALLATION_ID_HEADER, "").strip().lower()
    if not raw:
        return None
    try:
        value = UUID(raw)
    except (ValueError, AttributeError):
        return None
    return value if value.version == 4 and str(value) == raw else None


def _android_code24_or_later(request: Request | None) -> bool:
    if request is None:
        return False
    try:
        return int(request.headers.get("X-Client-Version-Code", "")) >= 24
    except (TypeError, ValueError):
        return False


def _shift_opening_client_platform(
    request: Request | None,
    *,
    opening_action_id: str | None,
    was_offline: bool,
) -> str:
    """Bind every new shift to a protocol vintage and its client class.

    Native Android opens are durable outbox actions. Requiring their canonical
    causal prefix lets close prove that it came from the same retained local
    lifecycle without storing a hardware identifier or trusting a staff name.
    """
    platform = (
        request.headers.get("X-Client-Platform", "").strip().lower() if request is not None else ""
    ) or "web"
    if platform not in {"web", "android", "ios"}:
        raise BusinessRuleError(
            "The shift-opening client identity is invalid. Reload the app before opening a shift."
        )
    if was_offline and platform not in {"android", "ios"}:
        raise BusinessRuleError(
            "Saved shift openings are accepted only from a verified native app. "
            "Reconnect and retry from the tablet that captured this shift."
        )
    if platform == "android" and (
        opening_action_id is None
        or not opening_action_id.startswith(_ANDROID_SHIFT_OPEN_KEY_PREFIX)
        or not opening_action_id.removeprefix(_ANDROID_SHIFT_OPEN_KEY_PREFIX).strip()
    ):
        raise BusinessRuleError(
            "This Android app did not provide a durable shift identity. Update or "
            "restart the app, then retry the same saved shift; nothing was opened."
        )
    return platform


def _shift_opening_installation_id(
    request: Request | None,
    *,
    platform: str,
) -> UUID | None:
    raw_present = bool(
        request is not None and request.headers.get(_INSTALLATION_ID_HEADER, "").strip()
    )
    installation_id = _canonical_installation_id(request)
    if platform != "android":
        return None
    if raw_present and installation_id is None:
        raise BusinessRuleError(
            "This tablet sent an invalid installation identity. Restart or update "
            "the app, then retry the same saved shift; nothing was opened."
        )
    # Code21 did not send the installation header. Its retained causal key is
    # still accepted below for upgrade compatibility. Code24+ must persist the
    # stable installation UUID so a different employee on this same tablet can
    # close after clean account switching purges user-scoped Room rows.
    if installation_id is None and _android_code24_or_later(request):
        raise BusinessRuleError(
            "This tablet could not verify its installation identity. Restart the "
            "app, then retry the same saved shift; nothing was opened."
        )
    return installation_id


def _android_shift_close_identity_matches(
    shift: Shift,
    request: Request | None,
) -> bool:
    """True only for the causal close retained by the originating tablet.

    The suffix is a random local shift UUID in current Android builds. It is
    never returned by ShiftRead, so a web or different-device close cannot
    accidentally strand offline work captured against that lifecycle.
    """
    installation_id = shift.opening_client_installation_id
    if installation_id is not None:
        platform = (
            request.headers.get("X-Client-Platform", "").strip().lower()
            if request is not None
            else ""
        )
        return platform == "android" and _canonical_installation_id(request) == installation_id

    # Code21 rows opened after 0069 have no installation UUID, but do retain
    # the exact causal local suffix. Keep that compatibility path narrow.
    opening_key = shift.opening_action_id or ""
    if not opening_key.startswith(_ANDROID_SHIFT_OPEN_KEY_PREFIX):
        return False
    suffix = opening_key.removeprefix(_ANDROID_SHIFT_OPEN_KEY_PREFIX)
    if not suffix:
        return False
    close_key = getattr(request.state, "idempotency_key", None) if request is not None else None
    return close_key == f"{_ANDROID_SHIFT_CLOSE_KEY_PREFIX}{suffix}"


def _shift_read_installation_id(
    shift: Shift,
    request: Request | None,
) -> UUID | None:
    """Echo the installation UUID only to the exact installation that supplied it.

    The UUID is part of Android's retained causal-close proof. Returning it to
    an ordinary browser would let that browser copy the value into forged
    Android headers and bypass the protected recovery attestation. A matching
    tablet already knows the value, so echoing it there preserves its
    fail-closed offline ownership check without disclosing the proof.
    """

    installation_id = shift.opening_client_installation_id
    if installation_id is None or request is None:
        return None
    platform = request.headers.get("X-Client-Platform", "").strip().lower()
    supplied = _canonical_installation_id(request)
    if platform != "android" or supplied != installation_id:
        return None
    return installation_id


def _android_shift_origin_close_message(request: Request | None) -> str:
    platform = (
        request.headers.get("X-Client-Platform", "").strip().lower()
        if request is not None
        else ""
    )
    if platform == "android":
        return (
            "This Android app installation is not verified as the one that opened this shift. "
            "The shift remains open; a reinstalled app or another installation cannot close "
            "it while saved work may still be waiting."
        )
    return (
        "This shift was opened by the Android tablet and cannot be closed "
        "from this browser or a different app installation while saved "
        "work may still be waiting."
    )


def _require_idempotency(request: Request) -> tuple[str, str]:
    key = getattr(request.state, "idempotency_key", None)
    request_hash = getattr(request.state, "idempotency_request_hash", None)
    if not key or not request_hash:
        raise BusinessRuleError("Idempotency-Key header required for POS money writes")
    return str(key), str(request_hash)


async def _compute_points_with_multiplier(
    session,
    *,
    order: Order,
    order_lines: list[OrderLine],
    program: LoadedLoyaltyProgram,
    membership_multiplier: float = 1.0,
) -> tuple[int, bool]:
    """Loyalty point allocation — gaming only.

    Rules:
      - Gaming (PS5 / VR / simulator sessions): 2 points per ₹10 spent.
      - Food, drinks, hookah, streaming, event tickets: earn nothing. The
        points program is a gaming rewards ladder, not a general discount.
      - Multiplied by the customer's membership multiplier (e.g. 1.5× for Gold tier).

    Earned on what was actually collected: line_total_minor reflects
    line/membership discounts, but not order.manual_discount_minor or
    order.points_redeemed_minor (both order-level, layered on after line
    pricing). Scaling by the paid ratio stops a customer from re-earning
    points on money a discount or a points redemption already covered.

    record_payment folds any tip into order.total_minor before this runs
    (see app/api/v1/pos/router.py), so it must be excluded here from both
    the numerator and pre_discount_total — otherwise a tipped order's ratio
    gets pulled toward 1.0 by the tip and over-awards points on the
    discounted/redeemed portion of the bill.
    """
    order_lines = [line for line in order_lines if getattr(line, "voided_at", None) is None]
    if not order_lines:
        return 0, False  # no lines to attribute to gaming — nothing earned

    # Pull each line's menu item type in one query
    item_ids = [ol.menu_item_id for ol in order_lines]
    items = (
        (await session.execute(select(MenuItem).where(MenuItem.id.in_(item_ids)))).scalars().all()
    )
    type_by_id = {i.id: i.type for i in items}

    gaming_minor = 0
    for ol in order_lines:
        if type_by_id.get(ol.menu_item_id) != "gaming":
            continue
        gaming_minor += max(0, int(ol.line_total_minor or 0))

    taxable_total_minor = int(order.total_minor or 0) - int(order.tip_minor or 0)
    pre_discount_total = (
        taxable_total_minor
        + int(order.manual_discount_minor or 0)
        + int(order.points_redeemed_minor or 0)
    )
    paid_ratio = (
        min(1.0, taxable_total_minor / pre_discount_total) if pre_discount_total > 0 else 0.0
    )
    if gaming_minor <= 0 or paid_ratio <= 0:
        return 0, False
    rules = program.rules
    points = earned_gaming_points(
        gaming_minor=gaming_minor,
        paid_numerator=(
            int(rules.gaming_earn_points) * max(0, taxable_total_minor)
        ),
        paid_denominator=(
            int(rules.gaming_earn_rupees) * 100 * pre_discount_total
        ),
        multiplier=Decimal(str(membership_multiplier)),
    )
    return points, True


async def _upsert_and_attach_customer(
    session,
    *,
    company_id: UUID,
    phone: str,
    name: str | None,
    order: Order,
    at: datetime,
    directory_fence: CustomerDirectoryFence,
    program: LoadedLoyaltyProgram,
    order_lines: list[OrderLine] | None = None,
) -> tuple[Customer, int, int] | None:
    """Find or create customer by phone, bump visit_count + total_spent,
    award loyalty points (1× food, 2× gaming/hookah/streaming/events, × membership tier).
    """
    # Finalization has a pending Order(open->paid) update and Payment insert.
    # Resolve all customer/menu reads without autoflush, then attach the stable
    # customer ID before the single source-snapshot flush below. Otherwise a
    # query here can flush a paid invoice without its customer linkage and a
    # second UPDATE would correctly be rejected by the paid-source DB guard.
    with session.no_autoflush:
        if order.customer_id is not None:
            existing = (
                await session.execute(
                    select(Customer)
                    .where(
                        Customer.id == order.customer_id,
                        Customer.company_id == company_id,
                        Customer.deleted_at.is_(None),
                    )
                    .with_for_update()
                )
            ).scalar_one_or_none()
            # A deleted booking identity must not be replaced by whoever now
            # owns the same phone snapshot. Keep billing valid but skip all
            # customer/points mutation for this sale.
            if existing is None:
                return None
        else:
            if not directory_fence.allows_identity_mutation:
                return None
            existing = (
                await session.execute(
                    select(Customer)
                    .where(
                        Customer.company_id == company_id,
                        Customer.phone == phone,
                        Customer.deleted_at.is_(None),
                    )
                    .with_for_update()
                )
            ).scalar_one_or_none()
        # Use the authoritative checkout timestamp throughout this transaction.
        # In particular, the immutable loyalty settlement must match the invoice
        # issue time exactly rather than a second wall-clock sample.
        now = at

        # Resolve membership multiplier if the customer has an active plan.
        multiplier = 1.0
        if existing:
            sub = (
                await session.execute(
                    select(CustomerMembership, MembershipTier)
                    .join(
                        MembershipTier,
                        MembershipTier.id == CustomerMembership.tier_id,
                    )
                    .where(
                        CustomerMembership.customer_id == existing.id,
                        CustomerMembership.starts_at <= now,
                        CustomerMembership.expires_at > now,
                        CustomerMembership.revoked_at.is_(None),
                    )
                    .limit(1)
                )
            ).first()
            if sub:
                multiplier = float(sub.MembershipTier.point_multiplier or 1)

        points_earned, qualifying_paid_gaming = await _compute_points_with_multiplier(
            session,
            order=order,
            order_lines=order_lines or [],
            program=program,
            membership_multiplier=multiplier,
        )

    if existing:
        old_lifetime = int(existing.lifetime_gaming_points_earned or 0)
        new_lifetime = old_lifetime + int(points_earned)
        if new_lifetime > 2_147_483_647:
            raise BusinessRuleError("Lifetime gaming points exceed the supported storage limit.")
        existing.visit_count += 1
        existing.total_spent_minor += order.total_minor
        existing.last_visit_at = now
        existing.lifetime_gaming_points_earned = new_lifetime
        bonus = (
            await award_eligible_gaming_ranks(
                session, customer=existing, order=order, program=program, at=now
            )
            if qualifying_paid_gaming else 0
        )
        existing.loyalty_points = checked_points_add(
            int(existing.loyalty_points), int(points_earned) + bonus,
            label="Customer loyalty balance",
        )
        # Points are gaming-only now (see _compute_points_with_multiplier),
        # so every point earned is a gaming point — this counter just never
        # goes back down when loyalty_points is spent (see points.py rank_progress).
        # The rank-up bonus is credited to loyalty_points ONLY, never here —
        # crediting it here would let a bonus cascade into unlocking the next
        # rank too.
        if name and not existing.name and directory_fence.allows_identity_mutation:
            existing.name = name
        order.customer_id = existing.id
        return existing, int(points_earned), bonus
    else:
        customer = Customer(
            id=uuid4(),
            company_id=company_id,
            phone=phone,
            name=name,
            visit_count=1,
            total_spent_minor=order.total_minor,
            first_visit_at=now,
            last_visit_at=now,
            loyalty_points=0,
            lifetime_gaming_points_earned=int(points_earned),
        )
        session.add(customer)
        order.customer_id = customer.id
        bonus = (
            await award_eligible_gaming_ranks(
                session, customer=customer, order=order, program=program, at=now
            )
            if qualifying_paid_gaming else 0
        )
        customer.loyalty_points = checked_points_add(
            0, int(points_earned) + bonus, label="Customer loyalty balance"
        )
        return customer, int(points_earned), bonus


class ShiftCloseRequest(BaseModel):
    counted_minor: int = Field(ge=0)


class ShiftRecoveryCloseRequest(BaseModel):
    """Protected recovery for an Android-origin shift whose tablet is unavailable.

    This is deliberately a separate contract from ordinary close.  A server
    cannot inspect an offline Room queue, so the protected owner must isolate
    the originating app before accepting that residual reconciliation risk.
    """

    counted_minor: int = Field(ge=0)
    reason: str = Field(min_length=12, max_length=500)
    acknowledge_origin_tablet_quarantined: Literal[True]

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if len(normalized) < 12:
            raise ValueError("Explain the recovery reason in at least 12 characters")
        return normalized


class ShiftRecoveryCandidateRead(BaseModel):
    """Exact branch-scoped Android shift eligible for protected recovery."""

    id: UUID
    branch_id: UUID
    terminal_id: UUID
    terminal_name: str
    terminal_device_id: str | None
    terminal_is_active: bool
    opened_at: datetime
    opened_by: UUID
    opened_by_name: str | None
    opening_float_minor: int
    expected_minor: int
    opening_protocol_revision: int
    opening_client_platform: Literal["android"]
    opening_client_installation_recorded: bool


def _is_new_protocol_android_shift(shift: Shift) -> bool:
    return (
        shift.opening_protocol_revision == _SHIFT_OPENING_PROTOCOL_REVISION
        and shift.opening_client_platform == "android"
    )


def _require_recovery_shift_scope(
    shift: Shift | None,
    *,
    tenant: TenantContext,
) -> Shift:
    """Allow an audit recovery to cross terminals, never tenants or branches."""

    if tenant.branch_id is None:
        raise BusinessRuleError(
            "This account has no branch assigned. Assign one before recovering a shift."
        )
    if shift is None or shift.company_id != tenant.company_id:
        raise NotFoundError("Shift not found for this company.")
    if shift.branch_id != tenant.branch_id:
        raise BusinessRuleError("Shift belongs to a different branch.")
    return shift


async def _paid_total(session, order_id: UUID) -> int:
    return int(
        (
            await session.execute(
                select(func.coalesce(func.sum(Payment.amount_minor), 0)).where(
                    Payment.order_id == order_id
                )
            )
        ).scalar_one()
        or 0
    )


def _empty_pos_payment_breakdown() -> dict[str, int]:
    return dict.fromkeys(_POS_PAYMENT_METHOD_ORDER, 0)


def _canonical_pos_payment_breakdown(
    breakdown: dict[str, int],
    *,
    expected_total_minor: int,
) -> dict[str, int]:
    """Return the fixed five-rail settlement shape used by the Sheets mirror.

    The paid order remains the one revenue event. These values only explain
    how that amount was collected, so their sum must match the order exactly.
    """

    expected_keys = set(_POS_PAYMENT_METHOD_ORDER)
    if set(breakdown) != expected_keys:
        raise BusinessRuleError("POS payment breakdown has unsupported rails")
    canonical: dict[str, int] = {}
    for rail in _POS_PAYMENT_METHOD_ORDER:
        amount = breakdown[rail]
        if isinstance(amount, bool) or not isinstance(amount, int) or amount < 0:
            raise BusinessRuleError("POS payment breakdown has an invalid amount")
        canonical[rail] = amount
    if sum(canonical.values()) != expected_total_minor:
        raise BusinessRuleError("POS payment breakdown does not match the finalized order total")
    return canonical


async def _final_payment_breakdown(
    session,
    *,
    order_id: UUID,
    already_paid_minor: int,
    current_method: PosPaymentMethod,
    current_amount_minor: int,
    expected_total_minor: int,
) -> dict[str, int]:
    """Build an exact per-rail total at the final payment boundary.

    Existing payments are read only for a true split settlement. The current
    unflushed payment is supplied explicitly, avoiding any dependency on ORM
    autoflush timing.
    """

    breakdown = _empty_pos_payment_breakdown()
    if already_paid_minor:
        existing_rows = (
            await session.execute(
                select(
                    effective_payment_method(),
                    func.coalesce(func.sum(Payment.amount_minor), 0),
                )
                .where(Payment.order_id == order_id)
                .group_by(effective_payment_method())
            )
        ).all()
        existing_total = 0
        for method, amount in existing_rows:
            if method not in breakdown:
                raise BusinessRuleError("POS payment uses an unsupported rail")
            rail_amount = int(amount or 0)
            if rail_amount < 0:
                raise BusinessRuleError("POS payment rail total cannot be negative")
            breakdown[method] += rail_amount
            existing_total += rail_amount
        if existing_total != already_paid_minor:
            raise BusinessRuleError("Stored POS payments do not match the order's paid balance")

    breakdown[current_method] += current_amount_minor
    return _canonical_pos_payment_breakdown(
        breakdown,
        expected_total_minor=expected_total_minor,
    )


async def _final_payment_bundle_breakdown(
    session,
    *,
    order_id: UUID,
    already_paid_minor: int,
    payments: list[PaymentBundleLegCreate],
    expected_total_minor: int,
) -> dict[str, int]:
    """Build the complete five-rail breakdown before any bundle row is added."""

    breakdown = _empty_pos_payment_breakdown()
    if already_paid_minor:
        existing_rows = (
            await session.execute(
                select(
                    effective_payment_method(),
                    func.coalesce(func.sum(Payment.amount_minor), 0),
                )
                .where(Payment.order_id == order_id)
                .group_by(effective_payment_method())
            )
        ).all()
        existing_total = 0
        for method, amount in existing_rows:
            if method not in breakdown:
                raise BusinessRuleError("POS payment uses an unsupported rail")
            rail_amount = int(amount or 0)
            if rail_amount < 0:
                raise BusinessRuleError("POS payment rail total cannot be negative")
            breakdown[method] += rail_amount
            existing_total += rail_amount
        if existing_total != already_paid_minor:
            raise BusinessRuleError("Stored POS payments do not match the order's paid balance")

    for payment in payments:
        breakdown[payment.method] += payment.amount_minor
    return _canonical_pos_payment_breakdown(
        breakdown,
        expected_total_minor=expected_total_minor,
    )


async def _require_active_order_lines(
    session,
    order_id: UUID,
    *,
    operation: str,
) -> None:
    active_line_count = (
        await session.execute(
            select(func.count())
            .select_from(OrderLine)
            .where(
                OrderLine.order_id == order_id,
                OrderLine.voided_at.is_(None),
            )
        )
    ).scalar_one()
    if not active_line_count:
        raise BusinessRuleError(f"This direct order has no active items and cannot be {operation}.")


def _validated_pos_financial_time(
    *,
    request: Request,
    occurred_at: datetime,
    shift: Shift,
    now: datetime,
    action_name: str,
) -> datetime:
    """Validate captured offline time while retaining server receipt time."""
    if occurred_at.tzinfo is None:
        raise BusinessRuleError(f"{action_name} time must include a timezone.")
    captured = occurred_at.astimezone(timezone.utc)
    if captured > now + timedelta(minutes=5):
        raise BusinessRuleError(
            "This tablet's clock is ahead of the server. Correct the device time, "
            "reopen Refunds, and try again."
        )
    if captured < now - timedelta(days=7):
        raise BusinessRuleError(
            f"This saved {action_name.lower()} is more than 7 days old. A protected "
            "owner must reconcile it before another refund is attempted."
        )
    was_offline = request.headers.get("X-Offline-Captured", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    header_time = request.headers.get("X-Client-Occurred-At")
    if was_offline:
        if not header_time:
            raise BusinessRuleError(
                f"Offline {action_name.lower()} is missing captured-time provenance."
            )
        try:
            provenance_time = datetime.fromisoformat(
                header_time.strip().replace("Z", "+00:00")
            ).astimezone(timezone.utc)
        except (TypeError, ValueError) as exc:
            raise BusinessRuleError(
                f"Offline {action_name.lower()} has invalid captured-time provenance."
            ) from exc
        if abs((provenance_time - captured).total_seconds()) > 1:
            raise BusinessRuleError(
                f"Saved {action_name.lower()} time does not match its audit provenance. "
                "Nothing was posted."
            )
    elif captured < shift.opened_at - timedelta(minutes=5):
        raise BusinessRuleError(
            f"{action_name} time is before this shift opened. Return to the correct "
            "shift and try again."
        )
    return captured


def _captured_pos_financial_evidence_after_value_moved(
    *,
    request: Request,
    occurred_at: datetime,
    earliest_server_at: datetime,
    server_now: datetime,
) -> tuple[datetime, bool]:
    """Preserve client/provider time without rejecting a real-world payout.

    `server_now` is always the accounting/receipt time. The returned timestamp
    is evidence only; the boolean tells audit/UI whether the evidence is
    consistent with the server-confirmed start and optional offline headers.
    A skewed or stale device must never erase cash/provider money that staff
    have already attested moved.
    """
    timezone_present = occurred_at.tzinfo is not None
    captured = (
        occurred_at.astimezone(timezone.utc)
        if timezone_present
        else occurred_at.replace(tzinfo=timezone.utc)
    )
    reconciled = (
        timezone_present
        and earliest_server_at <= captured <= server_now + timedelta(minutes=5)
        and captured >= server_now - timedelta(days=7)
    )
    was_offline = request.headers.get("X-Offline-Captured", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    if was_offline:
        header_time = request.headers.get("X-Client-Occurred-At")
        if not header_time:
            reconciled = False
        else:
            try:
                provenance_time = datetime.fromisoformat(header_time.strip().replace("Z", "+00:00"))
                if provenance_time.tzinfo is None:
                    reconciled = False
                else:
                    provenance_time = provenance_time.astimezone(timezone.utc)
                    reconciled = (
                        reconciled and abs((provenance_time - captured).total_seconds()) <= 1
                    )
            except (TypeError, ValueError):
                reconciled = False
    return captured, reconciled


async def _allocate_pos_refund_receipt(
    session,
    *,
    company_id: UUID,
    branch_id: UUID,
    occurred_at: datetime,
) -> tuple[str, str]:
    branch = await session.get(Branch, branch_id)
    company = await session.get(Company, company_id)
    if branch is None or company is None or branch.company_id != company_id:
        raise BusinessRuleError(
            "Cannot issue the refund receipt because the branch identity is invalid."
        )
    return await InvoiceNumberService(session).allocate(
        company_id=company_id,
        branch_id=branch_id,
        prefix="R",
        series="pos_refund",
        at=occurred_at,
        timezone_name=branch.timezone or company.timezone,
    )


def _pos_refund_request_read(
    refund_request: PosRefundRequest,
    *,
    order: Order,
    handoff: PosRefundCashHandoff | None = None,
    cash_completion: PosRefundCashHandoffCompletion | None = None,
    provider_start: PosRefundProviderPayoutStart | None = None,
    provider_completion: PosRefundProviderSettlement | None = None,
    refund: Refund | None = None,
    withdrawal: PosRefundWithdrawal | None = None,
    actor_names: dict[UUID, str] | None = None,
) -> PosRefundRequestRead:
    actor_names = actor_names or {}
    status_value: str = (
        "settled"
        if refund is not None
        else "withdrawn"
        if withdrawal is not None
        else "cash_handed_over_pending_accounting"
        if cash_completion is not None
        else "provider_completed_pending_accounting"
        if provider_completion is not None
        else "cash_handoff_in_progress"
        if handoff is not None
        else "provider_payout_in_progress"
        if provider_start is not None
        else "accepted_cash_due"
        if refund_request.settlement_method == "cash"
        else "accepted_provider_due"
    )
    return PosRefundRequestRead(
        id=refund_request.id,
        order_id=refund_request.order_id,
        shift_id=refund_request.shift_id,
        branch_id=refund_request.branch_id,
        terminal_id=refund_request.terminal_id,
        amount_minor=int(refund_request.amount_minor),
        reason_code=refund_request.reason_code,
        mode=refund_request.mode,
        settlement_method=refund_request.settlement_method,
        status=status_value,
        accepted_at=refund_request.accepted_at,
        handoff_started_at=handoff.started_at if handoff else None,
        settled_at=(refund.settled_at or refund.created_at) if refund else None,
        withdrawn_at=withdrawal.withdrawn_at if withdrawal else None,
        external_reference=(
            refund.external_reference
            if refund
            else provider_completion.external_reference
            if provider_completion
            else None
        ),
        receipt_no=refund.receipt_no if refund else None,
        refund_id=refund.id if refund else None,
        client_action_id=refund_request.client_action_id,
        accepted_by=refund_request.approved_by,
        accepted_by_name=actor_names.get(refund_request.approved_by),
        handoff_started_by=handoff.started_by if handoff else None,
        handoff_started_by_name=(actor_names.get(handoff.started_by) if handoff else None),
        cash_handed_over_at=(cash_completion.handed_over_at if cash_completion else None),
        cash_handed_over_recorded_at=(cash_completion.recorded_at if cash_completion else None),
        cash_handed_over_by=(cash_completion.recorded_by if cash_completion else None),
        cash_handed_over_by_name=(
            actor_names.get(cash_completion.recorded_by) if cash_completion else None
        ),
        provider_payout_started_at=(provider_start.started_at if provider_start else None),
        provider_payout_started_by=(provider_start.started_by if provider_start else None),
        provider_payout_started_by_name=(
            actor_names.get(provider_start.started_by) if provider_start else None
        ),
        provider_completed_at=(
            provider_completion.provider_settled_at if provider_completion else None
        ),
        provider_completion_recorded_at=(
            provider_completion.created_at if provider_completion else None
        ),
        provider_completed_by=(provider_completion.settled_by if provider_completion else None),
        provider_completed_by_name=(
            actor_names.get(provider_completion.settled_by) if provider_completion else None
        ),
        settled_by=refund.settled_by if refund else None,
        settled_by_name=(actor_names.get(refund.settled_by) if refund else None),
        client_occurred_at=(
            refund.client_occurred_at
            if refund
            else cash_completion.handed_over_at
            if cash_completion
            else provider_completion.provider_settled_at
            if provider_completion
            else None
        ),
        captured_time_reconciled=(
            refund.captured_time_reconciled
            if refund
            else cash_completion.captured_time_reconciled
            if cash_completion
            else provider_completion.captured_time_reconciled
            if provider_completion
            else None
        ),
        provider_evidence_reconciled=(
            refund.provider_evidence_reconciled
            if refund
            else provider_completion.provider_evidence_reconciled
            if provider_completion
            else None
        ),
        withdrawn_by=withdrawal.withdrawn_by if withdrawal else None,
        withdrawn_by_name=(actor_names.get(withdrawal.withdrawn_by) if withdrawal else None),
        provider_verification_status=(withdrawal.verification_status if withdrawal else None),
        provider_verification_reference=(withdrawal.verification_reference if withdrawal else None),
        provider_verified_at=withdrawal.verified_at if withdrawal else None,
        customer_spend_reconciled=(refund.customer_spend_reconciled if refund else None),
        loyalty_reconciliation_state=(refund.loyalty_reconciliation_state if refund else None),
        note=refund_request.note,
    )


def _validate_confirmed_payment_balance(
    payload: PaymentCreate,
    *,
    order_total_minor: int,
    due_minor: int,
) -> None:
    """Protect a cashier-confirmed full settlement from stale bill state."""
    if (
        payload.expected_order_total_minor is not None
        and payload.expected_order_total_minor != order_total_minor
    ):
        raise BusinessRuleError(
            "Order total changed before payment. Reload the exact bill before collecting money."
        )
    if payload.expected_due_minor is not None and payload.expected_due_minor != due_minor:
        raise BusinessRuleError(
            "Order balance changed before payment. Reload the exact amount due before collecting money."
        )
    if due_minor > 0 and payload.amount_minor != due_minor:
        raise BusinessRuleError(
            "Split payments are not enabled. Payment must equal the exact amount due."
        )


def _validate_confirmed_payment_bundle_balance(
    payload: PaymentBundleCreate,
    *,
    order_total_minor: int,
    due_minor: int,
) -> None:
    """Reject stale or incomplete multi-rail collection before writing money."""

    if (
        payload.expected_order_total_minor is not None
        and payload.expected_order_total_minor != order_total_minor
    ):
        raise BusinessRuleError(
            "Order total changed before payment. Reload the exact bill before collecting money."
        )
    if payload.expected_due_minor is not None and payload.expected_due_minor != due_minor:
        raise BusinessRuleError(
            "Order balance changed before payment. Reload the exact amount due "
            "before collecting money."
        )
    bundle_total = sum(payment.amount_minor for payment in payload.payments)
    if bundle_total != due_minor:
        raise BusinessRuleError(
            "Payment bundle must equal the exact amount due across all tender methods."
        )


def _stored_line_gross_amount(line: OrderLine, *, price_includes_tax: bool) -> int:
    """Recover the snapshotted pre-membership amount without current menu prices."""
    discount = int(line.discount_minor or 0)
    if price_includes_tax:
        return max(0, int(line.line_total_minor or 0) + discount)
    return max(0, int(line.taxable_value_minor or 0) + discount)


async def _reprice_unpaid_order_for_customer(
    session,
    *,
    order: Order,
    company_id: UUID,
) -> None:
    """Apply the attached customer's current membership to stored gross lines.

    Repricing uses each order line's existing gross snapshot, not today's menu
    price. A session line uses its GamingSession tax/price-mode snapshot, so a
    later station or catalog edit cannot rewrite the service already consumed.
    """
    lines = (
        (
            await session.execute(
                select(OrderLine)
                .where(
                    OrderLine.order_id == order.id,
                    OrderLine.voided_at.is_(None),
                )
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    if not lines:
        raise BusinessRuleError("order has no lines to price")

    item_ids = {line.menu_item_id for line in lines}
    items = (
        (
            await session.execute(
                select(MenuItem).where(
                    MenuItem.company_id == company_id,
                    MenuItem.id.in_(item_ids),
                )
            )
        )
        .scalars()
        .all()
    )
    items_by_id = {item.id: item for item in items}
    if len(items_by_id) != len(item_ids):
        raise BusinessRuleError(
            "An order item is missing from the catalog. Ask a protected owner to reconcile it."
        )

    session_row = (
        await session.execute(
            select(GamingSession, Station)
            .join(Station, Station.id == GamingSession.station_id)
            .where(GamingSession.order_id == order.id)
            .limit(1)
        )
    ).first()
    gaming_session = session_row[0] if session_row else None
    station = session_row[1] if session_row else None
    requested_gaming_minutes = (
        max(0, int(gaming_session.billable_minutes or 0))
        if gaming_session
        and station
        and station.type == "ps5"
        and not is_package_billed(gaming_session)
        else 0
    )
    requested_hookah_count = 1 if gaming_session and station and station.type == "hookah" else 0
    benefits = await reserve_membership_benefits(
        session,
        order=order,
        company_id=company_id,
        requested_gaming_minutes=requested_gaming_minutes,
        requested_hookah_count=requested_hookah_count,
    )

    pricing = OrderPricingService(session)
    for line in lines:
        item = items_by_id[line.menu_item_id]
        is_session_line = bool(gaming_session and item.sku.startswith("SESSION-"))
        price_includes_tax = bool(item.price_includes_tax)
        item_type = item.type
        gross_amount = _stored_line_gross_amount(
            line,
            price_includes_tax=price_includes_tax,
        )
        tax_rate = Decimal(str(line.tax_rate or 0))
        if is_session_line:
            if gaming_session.rate_includes_tax is not None:
                price_includes_tax = bool(gaming_session.rate_includes_tax)
            gross_amount = int(gaming_session.amount_minor or gross_amount)
            tax_rate = Decimal(str(gaming_session.tax_rate or line.tax_rate or 0))
            item_type = (
                "hookah"
                if station and station.type == "hookah"
                else "streaming"
                if station and station.type == "streaming"
                else "gaming"
            )

        allowance_minor = 0
        if is_session_line and gaming_session and station:
            if (
                station.type == "ps5"
                and benefits.gaming_minutes
                and not is_package_billed(gaming_session)
            ):
                # A package session's amount_minor is a fixed, advertised
                # price (see gaming/router.py) with no proportional
                # relationship to billable_minutes — the elapsed-time waiver
                # math below would let a member leave minutes into a package
                # and have it waived almost in full. Free-minutes benefits
                # only apply to legacy open-ended (non-package) sessions.
                allowance_minor = gaming_minutes_allowance_minor(
                    gross_amount_minor=gross_amount,
                    billable_minutes=int(gaming_session.billable_minutes or 0),
                    reserved_minutes=benefits.gaming_minutes,
                    rate_per_hour_minor=int(gaming_session.rate_per_hour_minor or 0),
                )
            elif station.type == "hookah" and benefits.hookah_count:
                # A hookah allowance is a whole-session benefit.  Use the
                # snapshotted session gross, never today's station rate.
                allowance_minor = gross_amount

        priced = await pricing.price_time_based_line(
            company_id=company_id,
            branch_id=order.branch_id,
            amount_minor=gross_amount,
            tax_rate=tax_rate,
            rate_includes_tax=price_includes_tax,
            customer_id=order.customer_id,
            customer_phone=order.customer_phone,
            item_type=item_type,
            place_of_supply_state_code=order.place_of_supply_state_code,
            delivery_via=order.delivery_via,
            allowance_minor=allowance_minor,
        )
        qty = max(1, int(line.qty))
        line.unit_price_minor = int(
            (Decimal(priced.total_minor) / Decimal(qty)).quantize(
                Decimal("1"), rounding=ROUND_HALF_UP
            )
        )
        line.line_total_minor = priced.total_minor
        line.discount_minor = priced.discount_minor
        line.taxable_value_minor = priced.taxable_minor
        line.cgst_minor = priced.cgst_minor
        line.sgst_minor = priced.sgst_minor
        line.igst_minor = priced.igst_minor
        line.cess_minor = 0

    raw_total = sum(int(line.line_total_minor or 0) for line in lines)
    rounded_total, round_off = _round_to_rupee(raw_total)
    order.subtotal_minor = sum(int(line.taxable_value_minor or 0) for line in lines)
    line_discount_total = sum(int(line.discount_minor or 0) for line in lines)
    order.cgst_minor = sum(int(line.cgst_minor or 0) for line in lines)
    order.sgst_minor = sum(int(line.sgst_minor or 0) for line in lines)
    order.igst_minor = sum(int(line.igst_minor or 0) for line in lines)
    order.cess_minor = sum(int(line.cess_minor or 0) for line in lines)
    order.tax_minor = order.cgst_minor + order.sgst_minor + order.igst_minor + order.cess_minor
    order.round_off_minor = round_off
    # A cashier's manual discount and a customer's points redemption both
    # live outside this line-based recompute — preserve them (clamped so
    # neither can exceed the new total, e.g. if a membership just waived
    # most of the bill). Points must be re-requested at their PRIOR count,
    # never maxed out to fill the new total — this repricing preserves an
    # existing redemption, it doesn't grow it. Only preserve if the order's
    # customer is still the same one the points were reserved against —
    # attaching a different customer must never silently spend their points.
    order.manual_discount_minor, discount_after_manual, total_after_manual = apply_manual_discount(
        line_discount_total_minor=line_discount_total,
        manual_discount_minor=int(order.manual_discount_minor or 0),
        rounded_total_minor=rounded_total,
    )
    points_result = await reprice_existing_points_redemption(
        session,
        order=order,
        company_id=company_id,
        remaining_minor=total_after_manual,
    )
    order.points_redeemed_minor, order.discount_minor, order.total_minor = apply_points_redemption(
        discount_so_far_minor=discount_after_manual,
        points_redeemed_minor=points_result.amount_minor,
        remaining_total_minor=total_after_manual,
    )


async def _source_label(session, order: Order) -> str | None:
    """Human label for where an order came from: its table, or (for a
    gaming/hookah session sent to POS) the station that billed it."""
    if order.table_id is not None:
        table = await session.get(Table, order.table_id)
        return f"Table {table.code}" if table else None
    row = (
        await session.execute(
            select(Station.name)
            .join(GamingSession, GamingSession.station_id == Station.id)
            .where(GamingSession.order_id == order.id)
            .limit(1)
        )
    ).scalar_one_or_none()
    return row


def _pricing_line_request(line: OrderLineCreate) -> LineRequest:
    """Translate IDs/quantities only; pricing resolves every mutable fact."""
    return LineRequest(
        menu_item_id=line.menu_item_id,
        qty=int(line.qty),
        variant_id=line.variant_id,
        modifiers=tuple(
            ModifierSelection(
                modifier_id=selection.modifier_id,
                quantity=selection.qty,
            )
            for selection in (line.modifiers or ())
        ),
    )


def _validate_client_line_ids(lines: list[OrderLineCreate]) -> None:
    """Reject an ambiguous offline batch before it reaches a DB constraint."""
    client_ids = [line.client_line_id for line in lines if line.client_line_id is not None]
    if len(client_ids) != len(set(client_ids)):
        raise BusinessRuleError(
            "The same offline line action appears more than once. Reload the table bill "
            "and retry the unsent round once."
        )


async def _reject_persisted_client_line_ids(
    session,
    *,
    order_id: UUID,
    lines: list[OrderLineCreate],
) -> None:
    """Turn a replay under a different request key into a stable conflict.

    The caller holds the parent Order lock, so this check and the later line
    inserts serialize with every API append. The partial unique index remains
    the last-resort database invariant for writes outside the API.
    """
    requested = {line.client_line_id for line in lines if line.client_line_id is not None}
    if not requested:
        return
    collisions = set(
        (
            await session.execute(
                select(OrderLine.client_line_id).where(
                    OrderLine.order_id == order_id,
                    OrderLine.client_line_id.in_(requested),
                )
            )
        )
        .scalars()
        .all()
    )
    if collisions:
        raise ConflictError(
            "One or more table-item actions were already saved under a different "
            "request. Reload the bill; do not submit those items again.",
            details={
                "client_line_ids": sorted(str(value) for value in collisions),
            },
        )


def _require_checkout_version(order: Order, expected: int, *, operation: str) -> None:
    current = max(1, int(order.checkout_version or 1))
    if expected != current:
        raise BusinessRuleError(
            f"This bill changed before {operation}. Reload it and review the latest "
            "items before trying again.",
            details={
                "expected_checkout_version": expected,
                "current_checkout_version": current,
            },
        )


def _is_private_direct_open_order(order: Order) -> bool:
    return order.status == "open" and order.table_id is None and order.type != "session"


def _require_order_read_visibility(order: Order, tenant: TenantContext) -> None:
    if (
        _is_private_direct_open_order(order)
        and order.opened_by != tenant.user_id
        and not tenant.protected_access
    ):
        # Keep an unguessable order id from becoming a cross-cashier existence
        # oracle. Protected owners retain discovery for orphan reconciliation.
        raise NotFoundError("Order not found for this company.")


def _require_private_direct_draft_creator(
    order: Order,
    tenant: TenantContext,
    *,
    operation: str,
) -> None:
    """Keep an unpublished direct draft writable only by its creator.

    Protected owners may discover these rows for reconciliation, but must use
    the explicit reasoned recovery or whole-order void workflow before acting
    on another cashier's draft. Ordinary users receive no existence signal.
    """
    if not _is_private_direct_open_order(order) or order.opened_by == tenant.user_id:
        return
    if tenant.protected_access:
        raise BusinessRuleError(
            f"This private direct draft belongs to another cashier and cannot be {operation}. "
            "Use Recover to POS with an audit reason, or void the order with a reason."
        )
    raise NotFoundError("Order not found for this company.")


def _require_settlement_metadata_version(
    order: Order,
    expected: int | None,
    *,
    operation: str,
) -> None:
    """Require optimistic concurrency for shared bills awaiting settlement.

    Direct, open POS orders retain backward compatibility for older clients,
    although any client that supplies a version still receives stale-write
    protection. A held bill is shared between operational screens and tills,
    so accepting an unversioned customer/benefit mutation would allow one
    cashier to overwrite a bill another cashier just reviewed.
    """
    if expected is None:
        if order.status == "held":
            raise BusinessRuleError(
                f"Reload this shared bill before {operation}; its current checkout "
                "version is required.",
                details={
                    "current_checkout_version": max(
                        1,
                        int(order.checkout_version or 1),
                    )
                },
            )
        return
    _require_checkout_version(order, expected, operation=operation)


async def _kitchen_item_ids(
    session,
    *,
    company_id: UUID,
    menu_item_ids: list[UUID],
) -> set[UUID]:
    """Return requested items that belong on the kitchen display."""
    return set(
        (
            await session.execute(
                select(MenuItem.id).where(
                    MenuItem.company_id == company_id,
                    MenuItem.id.in_(menu_item_ids),
                    MenuItem.type.in_(_KITCHEN_ITEM_TYPES),
                )
            )
        )
        .scalars()
        .all()
    )


async def _materialize_legacy_kitchen_line_state(session, order: Order) -> None:
    """Backfill an old all-queued batch while its order row is locked.

    The previous KDS changed only Order.kitchen_state. This must run before a
    late line is inserted and the mirror is reset to received, otherwise old
    served dishes and the genuinely new line become indistinguishable.
    """
    target_status = _KITCHEN_LINE_STATUS_BY_ORDER_STATE.get(order.kitchen_state)
    if target_status in {None, "queued"}:
        return
    existing_lines = (
        (
            await session.execute(
                select(OrderLine)
                .join(MenuItem, MenuItem.id == OrderLine.menu_item_id)
                .where(
                    OrderLine.order_id == order.id,
                    OrderLine.voided_at.is_(None),
                    MenuItem.company_id == order.company_id,
                    MenuItem.type.in_(_KITCHEN_ITEM_TYPES),
                )
                .order_by(OrderLine.created_at, OrderLine.id)
            )
        )
        .scalars()
        .all()
    )
    if not existing_lines or any(
        (line.kitchen_status or "queued") != "queued" for line in existing_lines
    ):
        return
    for line in existing_lines:
        line.kitchen_status = target_status
        if target_status == "served":
            # Migration 0042 materialises every legacy served batch. This is
            # the fail-safe for an anomalous row created by an older writer
            # after that migration: preserve the best historical event time
            # instead of falsely treating a late append as today's service.
            line.kitchen_served_at = (
                getattr(line, "kitchen_served_at", None)
                or getattr(order, "updated_at", None)
                or getattr(order, "kitchen_ready_at", None)
                or getattr(line, "updated_at", None)
                or getattr(line, "kitchen_released_at", None)
                or getattr(line, "created_at", None)
                or datetime.now(timezone.utc)
            )
        else:
            line.kitchen_served_at = None


async def _reaggregate_active_order_lines(
    session,
    *,
    order: Order,
    company_id: UUID,
) -> list[OrderLine]:
    """Rebuild a live bill from non-voided snapshots only.

    Appends and reasoned voids share this path so every subtotal, discount,
    redemption, receipt, and payment precondition uses the same active cohort.
    """
    active_lines = (
        (
            await session.execute(
                select(OrderLine)
                .where(
                    OrderLine.order_id == order.id,
                    OrderLine.voided_at.is_(None),
                )
                .order_by(OrderLine.created_at, OrderLine.id)
                .with_for_update(of=OrderLine)
            )
        )
        .scalars()
        .all()
    )
    if not active_lines:
        raise BusinessRuleError(
            "A live bill must keep at least one active item. Void the whole bill "
            "with a reason if it should be cancelled."
        )

    sub_inclusive = sum(int(line.line_total_minor or 0) for line in active_lines)
    rounded, round_off = _round_to_rupee(sub_inclusive)
    order.subtotal_minor = sum(int(line.taxable_value_minor or 0) for line in active_lines)
    order.cgst_minor = sum(int(line.cgst_minor or 0) for line in active_lines)
    order.sgst_minor = sum(int(line.sgst_minor or 0) for line in active_lines)
    order.igst_minor = sum(int(line.igst_minor or 0) for line in active_lines)
    order.cess_minor = sum(int(line.cess_minor or 0) for line in active_lines)
    line_discount_total = sum(int(line.discount_minor or 0) for line in active_lines)
    order.tax_minor = order.cgst_minor + order.sgst_minor + order.igst_minor + order.cess_minor
    order.round_off_minor = round_off

    (
        order.manual_discount_minor,
        discount_after_manual,
        total_after_manual,
    ) = apply_manual_discount(
        line_discount_total_minor=line_discount_total,
        manual_discount_minor=int(order.manual_discount_minor or 0),
        rounded_total_minor=rounded,
    )
    points_result = await reprice_existing_points_redemption(
        session,
        order=order,
        company_id=company_id,
        remaining_minor=total_after_manual,
    )
    (
        order.points_redeemed_minor,
        order.discount_minor,
        order.total_minor,
    ) = apply_points_redemption(
        discount_so_far_minor=discount_after_manual,
        points_redeemed_minor=points_result.amount_minor,
        remaining_total_minor=total_after_manual,
    )
    return list(active_lines)


async def _release_table_if_no_active_orders(session, order: Order) -> None:
    """Free a table only when no other legacy/open ticket still owns it."""
    if order.table_id is None:
        return
    other_active = int(
        (
            await session.execute(
                select(func.count(Order.id)).where(
                    Order.table_id == order.table_id,
                    Order.id != order.id,
                    Order.status.in_(("open", "held")),
                )
            )
        ).scalar_one()
        or 0
    )
    if other_active:
        return
    table = await session.get(Table, order.table_id)
    if table and table.status == "occupied":
        table.status = "available"


def _order_line_read(line: OrderLine, item: MenuItem) -> OrderLineRead:
    return OrderLineRead(
        id=line.id,
        client_line_id=getattr(line, "client_line_id", None),
        menu_item_id=line.menu_item_id,
        variant_id=line.variant_id,
        variant_snapshot=getattr(line, "variant_snapshot", None),
        modifiers=line.modifiers,
        name=line.menu_item_name_snapshot,
        sku=item.sku,
        hsn_or_sac=line.hsn_or_sac or item.hsn_code or "",
        qty=float(line.qty),
        unit_price_minor=int(line.unit_price_minor),
        line_total_minor=int(line.line_total_minor),
        taxable_value_minor=int(line.taxable_value_minor),
        tax_rate=float(line.tax_rate),
        cgst_minor=int(line.cgst_minor),
        sgst_minor=int(line.sgst_minor),
        igst_minor=int(line.igst_minor),
        note=line.note,
        kitchen_status=line.kitchen_status or "queued",
        kitchen_released_at=getattr(line, "kitchen_released_at", None),
        kitchen_round_no=getattr(line, "kitchen_round_no", None),
        voided_at=line.voided_at,
        voided_by=line.voided_by,
        void_reason=getattr(line, "void_reason", None),
        kitchen_void_acknowledged_at=getattr(line, "kitchen_void_acknowledged_at", None),
        kitchen_void_acknowledged_by=getattr(line, "kitchen_void_acknowledged_by", None),
    )


async def _build_order_read(session, order: Order) -> OrderRead:
    # Migration 0031 maintains checkout_version with a PostgreSQL trigger.
    # SQLAlchemy expires server-generated values after an UPDATE; reading the
    # expired attribute synchronously from this async response builder would
    # otherwise attempt implicit I/O and raise MissingGreenlet. Refresh only
    # real ORM instances whose version is expired (unit-test doubles are left
    # untouched).
    order_state = sa_inspect(order, raiseerr=False)
    if order_state is not None and "checkout_version" in order_state.expired_attributes:
        await session.refresh(order, attribute_names=["checkout_version"])
    line_rows = (
        await session.execute(
            select(OrderLine, MenuItem)
            .join(MenuItem, MenuItem.id == OrderLine.menu_item_id)
            .where(OrderLine.order_id == order.id)
            .order_by(OrderLine.created_at, OrderLine.id)
        )
    ).all()
    paid_minor = await _paid_total(session, order.id)
    due_minor = max(0, int(order.total_minor or 0) - paid_minor)
    benefits = await applied_benefits_for_order(session, order=order)
    active_line_rows = [row for row in line_rows if getattr(row[0], "voided_at", None) is None]
    voided_line_rows = [row for row in line_rows if getattr(row[0], "voided_at", None) is not None]
    return OrderRead(
        id=order.id,
        invoice_no=order.invoice_no,
        fiscal_year=order.fiscal_year,
        status=order.status,
        type=order.type,
        table_id=order.table_id,
        source_label=await _source_label(session, order),
        gaming_void_provenance=await gaming_void_provenance(session, order),
        subtotal_minor=order.subtotal_minor,
        discount_minor=order.discount_minor,
        manual_discount_minor=order.manual_discount_minor,
        points_redeemed_minor=order.points_redeemed_minor,
        points_redeemed=await points_redeemed_for_order(session, order=order),
        cgst_minor=order.cgst_minor,
        sgst_minor=order.sgst_minor,
        igst_minor=order.igst_minor,
        cess_minor=order.cess_minor,
        tax_minor=order.tax_minor,
        round_off_minor=order.round_off_minor,
        tip_minor=order.tip_minor,
        total_minor=order.total_minor,
        paid_minor=paid_minor,
        due_minor=due_minor,
        free_gaming_minutes_applied=benefits.gaming_minutes,
        free_hookah_count_applied=benefits.hookah_count,
        delivery_via=order.delivery_via,
        place_of_supply_state_code=order.place_of_supply_state_code,
        customer_name=order.customer_name,
        customer_phone=order.customer_phone,
        customer_gstin=order.customer_gstin,
        customer_state_code=order.customer_state_code,
        opened_at=order.opened_at,
        closed_at=order.closed_at,
        invoice_issued_at=order.invoice_issued_at,
        held_at=order.held_at,
        checkout_version=max(1, int(getattr(order, "checkout_version", 1) or 1)),
        lines=[_order_line_read(line, item) for line, item in active_line_rows],
        voided_lines=[_order_line_read(line, item) for line, item in voided_line_rows],
    )


def _mirror_quantity_text(value: object) -> str:
    quantity = Decimal(str(value or 0))
    if quantity < 0 or quantity.as_tuple().exponent < -3:
        raise BusinessRuleError("Order quantity cannot be mirrored safely")
    rendered = format(quantity, "f")
    if "." in rendered:
        rendered = rendered.rstrip("0").rstrip(".")
    return rendered or "0"


async def _enqueue_paid_order_mirror(
    session,
    *,
    order: Order,
    company_id: UUID,
    branch: Branch,
    actor_user_id: UUID,
    at: datetime,
    payment_method: str,
    payment_breakdown_minor: dict[str, int] | None,
    line_rows: list[tuple[OrderLine, MenuItem]],
) -> None:
    """Add one stable paid-order event to the caller-owned transaction."""

    company = await session.get(Company, company_id)
    if company is None:
        return
    actor = await session.get(User, actor_user_id)
    quantities = [_mirror_quantity_text(line.qty) for line, _item in line_rows]
    total_quantity = sum((Decimal(value) for value in quantities), Decimal(0))
    item_parts = [
        f"{quantity}× "
        f"{getattr(line, 'menu_item_name_snapshot', None) or getattr(item, 'name', 'Item')}"
        for (line, item), quantity in zip(line_rows, quantities, strict=True)
    ]
    description = ", ".join(item_parts)
    if len(description) > 4_000:
        description = description[:3_999] + "…"
    payload: dict[str, object] = {
        "branch": branch.name,
        "reference": order.invoice_no or str(order.id),
        "description": description,
        # Financial backup does not need customer identity. Keep names and
        # phone numbers in the access-controlled ERP customer directory.
        "customer": "",
        "quantity": _mirror_quantity_text(total_quantity),
        "amount_minor": int(order.total_minor or 0),
        "payment_method": payment_method,
        "actor": actor.name if actor else "",
        "status": "paid",
        "currency": getattr(company, "currency", ""),
        "order_id": str(order.id),
        "branch_id": str(order.branch_id),
        "fiscal_year": order.fiscal_year or "",
        "order_type": order.type,
        "taxable_minor": sum(
            int(getattr(line, "taxable_value_minor", 0) or 0) for line, _item in line_rows
        ),
        "cgst_minor": int(order.cgst_minor or 0),
        "sgst_minor": int(order.sgst_minor or 0),
        "igst_minor": int(order.igst_minor or 0),
        "cess_minor": int(order.cess_minor or 0),
        "round_off_minor": int(order.round_off_minor or 0),
        "tip_minor": int(order.tip_minor or 0),
    }
    if payment_breakdown_minor is not None:
        payload["payment_breakdown_minor"] = _canonical_pos_payment_breakdown(
            payment_breakdown_minor,
            expected_total_minor=int(order.total_minor or 0),
        )
    await enqueue_google_sheets_event_if_enabled(
        session,
        company_id=company_id,
        event_type="pos.order.paid",
        source_type="pos_order",
        source_id=str(order.id),
        source_revision="paid-v2",
        occurred_at=at,
        payload=payload,
    )


async def _finalize_order(
    session,
    *,
    order: Order,
    company_id: UUID,
    actor_user_id: UUID,
    at: datetime,
    payment_method: str = "unknown",
    payment_breakdown_minor: dict[str, int] | None = None,
    final_payment_bundle: list[Payment] | None = None,
    loyalty_program: LoadedLoyaltyProgram,
) -> None:
    """Issue the invoice and run every sale-finalization side effect once.

    The caller holds the order and shift row locks and has proved the balance
    is exactly settled.  Payments and membership-funded zero bills share this
    path so inventory, loyalty, table release, invoice identity, and allowance
    consumption cannot drift apart.
    """
    if order.status not in ("open", "held"):
        raise BusinessRuleError(f"cannot finalize an order in status={order.status}")
    branch = await session.get(Branch, order.branch_id)
    if not branch or branch.company_id != company_id or branch.deleted_at:
        raise NotFoundError("branch not found")
    directory_fence: CustomerDirectoryFence | None = None
    if order.customer_phone:
        _, directory_fence = await lock_customer_directory(
            session,
            company_id=company_id,
            captured_revision=order.customer_directory_revision,
            captured_company_id=(
                company_id if order.customer_directory_revision is not None else None
            ),
        )
    timezone_name = branch.timezone or await company_timezone(session, company_id)
    if not order.invoice_no:
        order.invoice_no, order.fiscal_year = await InvoiceNumberService(session).allocate(
            company_id=company_id,
            branch_id=order.branch_id,
            at=at,
            timezone_name=timezone_name,
        )

    # This row update is in the same database transaction as the invoice and
    # all other finalization effects. A rollback leaves the allowance reserved,
    # never half-consumed.
    await consume_membership_benefits(session, order_id=order.id, at=at)
    await consume_points_redemption(session, order_id=order.id, at=at)
    line_rows = (
        await session.execute(
            select(OrderLine, MenuItem)
            .join(MenuItem, MenuItem.id == OrderLine.menu_item_id)
            .where(
                OrderLine.order_id == order.id,
                OrderLine.voided_at.is_(None),
            )
            .order_by(OrderLine.created_at, OrderLine.id)
            .with_for_update(of=OrderLine)
        )
    ).all()
    order_lines = [line for line, _item in line_rows]
    if not order_lines:
        raise BusinessRuleError(
            "This bill has no active items. Reload it and resolve the cancelled lines "
            "before collecting payment."
        )

    # Payment is the release boundary for a direct POS order. Existing table
    # rounds are already stamped, and gaming/shisha item types are deliberately
    # outside the kitchen set. All writes commit atomically with the invoice.
    unreleased_kitchen = [
        line
        for line, item in line_rows
        if item.type in _KITCHEN_ITEM_TYPES and line.kitchen_released_at is None
    ]
    if unreleased_kitchen:
        highest_round = max(
            (
                int(line.kitchen_round_no or 0)
                for line, _item in line_rows
                if line.kitchen_released_at is not None
            ),
            default=0,
        )
        release_round = highest_round + 1
        for line in unreleased_kitchen:
            line.kitchen_released_at = at
            line.kitchen_round_no = release_round
            line.kitchen_status = "queued"
        order.kitchen_state = "received"
        order.kitchen_ready_at = None

    order.status = "paid"
    order.closed_at = at
    order.invoice_issued_at = at
    await _release_table_if_no_active_orders(session, order)

    # The invoice allocator has taken its Branch identity lock. Acquire the
    # collection fence before inventory, matching receipt stock restoration.
    from app.services.finance.tender_corrections import lock_sources

    await lock_sources(session, company_id)
    await deduct_for_order(
        session,
        order_id=order.id,
        order_lines=list(order_lines),
        branch_id=order.branch_id,
        created_by=actor_user_id,
    )
    loyalty_facts: tuple[Customer, int, int] | None = None
    if order.customer_phone:
        assert directory_fence is not None
        loyalty_facts = await _upsert_and_attach_customer(
            session,
            company_id=company_id,
            phone=order.customer_phone,
            name=order.customer_name,
            order=order,
            order_lines=list(order_lines),
            at=at,
            directory_fence=directory_fence,
            program=loyalty_program,
        )
    if final_payment_bundle is not None:
        # The payment insert guard needs the issued order row first, while the
        # loyalty settlement guard needs every payment leg already visible.
        # Keep both flushes inside the one checkout transaction.
        await session.flush()
        session.add_all(final_payment_bundle)
        await session.flush()
    if loyalty_facts is not None:
        customer, points_earned, rank_bonus_points = loyalty_facts
        await record_order_loyalty_settlement(
            session,
            order=order,
            customer=customer,
            points_earned=points_earned,
            rank_bonus_points_awarded=rank_bonus_points,
            at=at,
            program=loyalty_program,
        )
    await _enqueue_paid_order_mirror(
        session,
        order=order,
        company_id=company_id,
        branch=branch,
        actor_user_id=actor_user_id,
        at=at,
        payment_method=payment_method,
        payment_breakdown_minor=payment_breakdown_minor,
        line_rows=line_rows,
    )


# ----------- endpoints -----------
@router.get(
    "/receipt-business",
    response_model=ReceiptBusinessRead,
    summary="Get the current branch's receipt identity",
)
async def get_receipt_business(
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.read")),  # noqa: B008
) -> ReceiptBusinessRead:
    """Return only fields needed for billing and receipt rendering.

    Company/branch administration remains protected by ``settings.manage``. POS
    users get a projection for their JWT/terminal-resolved branch instead of
    access to integration URLs or payment-provider configuration.
    """

    if tenant.branch_id is None:
        raise BusinessRuleError("No current branch is assigned to this POS session.")

    row = (
        await session.execute(
            select(Company, Branch)
            .join(Branch, Branch.company_id == Company.id)
            .where(
                Company.id == tenant.company_id,
                Company.deleted_at.is_(None),
                Branch.id == tenant.branch_id,
                Branch.company_id == tenant.company_id,
                Branch.deleted_at.is_(None),
            )
        )
    ).one_or_none()
    if row is None:
        raise NotFoundError("Current POS branch was not found for this company.")
    company, branch = row
    return _receipt_business_read(company, branch)


@router.get(
    "/receipts",
    response_model=ReceiptHistoryPage,
    summary="List immutable POS receipts for cross-platform history sync",
)
async def list_receipt_history(
    request: Request,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.read")),  # noqa: B008
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    q: Annotated[str | None, Query(max_length=200)] = None,
    date_from: date | None = None,
    date_to: date | None = None,
    station_id: UUID | None = None,
    amount_minor: Annotated[int | None, Query(ge=0)] = None,
    method: PosPaymentMethod | None = None,
    staff_user_id: UUID | None = None,
) -> ReceiptHistoryPage:
    """Return newest-first finalized receipts with a stable opaque cursor.

    History is scoped to the authenticated company and branch, but not to the
    currently selected terminal. A shop's one active Hybrid workspace must
    still be able to read receipts produced by an archived historical till.
    Financial facts remain linked to their original terminal and shift in the
    response; no row is repointed or re-attributed.
    """
    if tenant.branch_id is None:
        raise BusinessRuleError(
            "This account has no branch assigned. Assign one before viewing receipts."
        )

    normalized_query = _normalized_receipt_query(q)
    filters = {"date_from": str(date_from) if date_from else None,
        "date_to": str(date_to) if date_to else None, "station_id": str(station_id) if station_id else None,
        "amount_minor": amount_minor, "method": method, "staff_user_id": str(staff_user_id) if staff_user_id else None}
    filtering = any(value is not None for value in filters.values())
    cursor_query = normalized_query
    allowed = {"q", "cursor", "limit", *filters}
    if set(request.query_params) - allowed or len(request.query_params.multi_items()) != len(request.query_params):
        raise BusinessRuleError("Unsupported or duplicate receipt investigation filter.")
    if filtering:
        if date_from and date_to and date_from > date_to:
            raise BusinessRuleError("Receipt date range is reversed.")
        zone = await company_timezone(session, tenant.company_id)
        filters["shop_timezone"] = zone
        cursor_query = json.dumps({"query": normalized_query, "filters": filters},sort_keys=True,separators=(",", ":"))
    stmt = select(Order).where(
        Order.company_id == tenant.company_id,
        Order.branch_id == tenant.branch_id,
        Order.status.in_(("paid", "refunded")),
        Order.invoice_no.is_not(None),
        Order.fiscal_year.is_not(None),
        Order.invoice_issued_at.is_not(None),
        Order.closed_at.is_not(None),
    )
    if date_from is not None or date_to is not None:
        zone = await company_timezone(session, tenant.company_id)
        if date_from is not None:
            lower, _ = local_date_bounds_utc(date_from, date_from, zone)
            stmt = stmt.where(Order.invoice_issued_at >= lower)
        if date_to is not None:
            _, upper = local_date_bounds_utc(date_to, date_to, zone)
            stmt = stmt.where(Order.invoice_issued_at < upper)
    if amount_minor is not None:
        stmt = stmt.where(Order.total_minor == amount_minor)
    if station_id is not None:
        stmt = stmt.where(exists().where(GamingSession.order_id == Order.id,
            GamingSession.company_id == tenant.company_id, GamingSession.station_id == station_id))
    if method is not None or staff_user_id is not None:
        leg = select(Payment.id).where(Payment.order_id == Order.id)
        if method is not None:
            leg = leg.where(effective_payment_method() == method)
        if staff_user_id is not None:
            leg = leg.where(Payment.recorded_by == staff_user_id)
        stmt = stmt.where(exists(leg))
    if normalized_query is not None:
        escaped_invoice = (
            normalized_query.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )
        search_filters = [Order.invoice_no.ilike(escaped_invoice, escape="\\")]
        if normalized_query.isdigit():
            search_filters.append(
                func.substring(Order.invoice_no, r"([0-9]+)$") == normalized_query
            )
        try:
            query_uuid = UUID(normalized_query)
        except ValueError:
            query_uuid = None
        if query_uuid is not None:
            search_filters.extend(
                [
                    Order.id == query_uuid,
                    Order.id.in_(
                        select(GamingSession.order_id)
                        .join(Station, Station.id == GamingSession.station_id)
                        .where(
                            GamingSession.id == query_uuid,
                            GamingSession.company_id == tenant.company_id,
                            Station.company_id == tenant.company_id,
                            Station.branch_id == tenant.branch_id,
                            GamingSession.order_id.is_not(None),
                        )
                    ),
                ]
            )
        stmt = stmt.where(or_(*search_filters))
    if cursor is not None:
        cursor_issued_at, cursor_order_id = _decode_receipt_cursor(
            cursor,
            query=cursor_query,
            company_id=tenant.company_id,
            branch_id=tenant.branch_id,
        )
        stmt = stmt.where(
            or_(
                Order.invoice_issued_at < cursor_issued_at,
                ((Order.invoice_issued_at == cursor_issued_at) & (Order.id < cursor_order_id)),
            )
        )
    rows = (
        (
            await session.execute(
                stmt.order_by(Order.invoice_issued_at.desc(), Order.id.desc()).limit(limit + 1)
            )
        )
        .scalars()
        .all()
    )
    has_more = len(rows) > limit
    page_orders = list(rows[:limit])
    items = await _receipt_history_reads(
        session,
        orders=page_orders,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
    )
    next_cursor: str | None = None
    if has_more and page_orders:
        last_order = page_orders[-1]
        assert last_order.invoice_issued_at is not None
        next_cursor = _encode_receipt_cursor(
            last_order.invoice_issued_at,
            last_order.id,
            query=cursor_query,
            company_id=tenant.company_id,
            branch_id=tenant.branch_id,
        )
    return ReceiptHistoryPage(
        shop_timezone=await company_timezone(session, tenant.company_id),
        items=items,
        next_cursor=next_cursor,
        has_more=has_more,
    )


async def load_finalized_receipt_order(
    order_id: UUID,
    session: SessionDep,
    tenant: TenantContext,
) -> Order:
    if tenant.branch_id is None:
        raise BusinessRuleError(
            "This account has no branch assigned. Assign one before viewing receipts."
        )
    order = (
        await session.execute(
            select(Order).where(
                Order.id == order_id,
                Order.company_id == tenant.company_id,
                Order.branch_id == tenant.branch_id,
                Order.status.in_(("paid", "refunded")),
                Order.invoice_no.is_not(None),
                Order.fiscal_year.is_not(None),
                Order.invoice_issued_at.is_not(None),
                Order.closed_at.is_not(None),
            )
        )
    ).scalar_one_or_none()
    if order is None:
        raise NotFoundError("Receipt not found for this company and branch.")
    return order


@router.get(
    "/receipts/{order_id}",
    response_model=ReceiptHistoryRead,
    summary="Get one immutable POS receipt with payment and Gaming provenance",
)
async def get_receipt_history(
    order_id: UUID,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.read")),  # noqa: B008
) -> ReceiptHistoryRead:
    order = await load_finalized_receipt_order(order_id, session, tenant)
    reads = await _receipt_history_reads(
        session,
        orders=[order],
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
    )
    return reads[0]


class ParticipantIntervalHistoryRead(BaseModel):
    id: UUID
    gaming_session_id: UUID
    participant_identity_id: UUID
    customer_id: UUID | None
    guest_name: str | None
    joined_at: datetime
    joined_play_elapsed_ms: int
    join_timing_source: str
    joined_by: UUID
    left_at: datetime | None
    left_play_elapsed_ms: int | None
    leave_timing_source: str | None
    left_by: UUID | None
    settlement_line_id: UUID | None = None
    settlement_id: UUID | None = None
    charge_basis: str


class ParticipantChargeHistoryRead(BaseModel):
    id: UUID
    gaming_session_id: UUID
    participant_identity_id: UUID
    settlement_id: UUID
    play_elapsed_ms: int
    interval_count: int
    charge_minor: int
    basis: str = "one_settled_charge_for_all_join_leave_intervals_of_this_identity"


class AddonHistoryRead(BaseModel):
    id: UUID
    gaming_session_id: UUID
    client_line_id: UUID
    menu_item_id: UUID
    menu_item_name_snapshot: str
    qty: int
    unit_price_minor: int
    line_total_minor: int
    created_at: datetime
    created_by: UUID
    voided_at: datetime | None
    voided_by: UUID | None
    void_reason: str | None
    provenance: str = "retained_session_addon_receipt"


class ReceiptInvestigationRead(BaseModel):
    receipt: ReceiptHistoryRead
    participant_intervals: list[ParticipantIntervalHistoryRead]
    participant_charges: list[ParticipantChargeHistoryRead]
    addons: list[AddonHistoryRead]
    audit_source_references: list[str]
    historical_evidence_note: str
    invoice_date_basis: str = "invoice_issued_at_in_shop_timezone"
    shop_timezone: str | None = None


@router.get("/receipts/{order_id}/investigation", response_model=ReceiptInvestigationRead)
async def investigate_receipt(order_id: UUID, session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.read"))):
    from app.models import GamingSessionParticipant, GamingParticipantSettlementLine, GamingSessionAddon
    receipt = await get_receipt_history(order_id, session, tenant)
    session_ids = [row.id for row in receipt.gaming_sessions]
    intervals = []
    charges = []
    addons = []
    if session_ids:
        settlement_rows = (await session.scalars(select(GamingParticipantSettlementLine).where(
            GamingParticipantSettlementLine.company_id == tenant.company_id,
            GamingParticipantSettlementLine.gaming_session_id.in_(session_ids)))).all()
        settled = {(row.gaming_session_id,row.participant_identity_id):row for row in settlement_rows}
        charges = [ParticipantChargeHistoryRead(**{key:getattr(row,key) for key in ParticipantChargeHistoryRead.model_fields if hasattr(row,key)}) for row in settlement_rows]
        for row in await session.scalars(select(GamingSessionParticipant).where(
            GamingSessionParticipant.company_id == tenant.company_id,
            GamingSessionParticipant.gaming_session_id.in_(session_ids)).order_by(GamingSessionParticipant.joined_at,GamingSessionParticipant.id)):
            charge = settled.get((row.gaming_session_id,row.participant_identity_id))
            values = {key:getattr(row,key) for key in ParticipantIntervalHistoryRead.model_fields if hasattr(row,key)}
            intervals.append(ParticipantIntervalHistoryRead(**values,
                settlement_line_id=charge.id if charge else None,
                settlement_id=charge.settlement_id if charge else None,
                charge_basis="identity_total_across_all_intervals_do_not_sum_rejoins" if charge else "no_retained_settlement"))
        for row in await session.scalars(select(GamingSessionAddon).where(
            GamingSessionAddon.company_id == tenant.company_id,
            GamingSessionAddon.gaming_session_id.in_(session_ids)).order_by(GamingSessionAddon.created_at,GamingSessionAddon.id)):
            addons.append(AddonHistoryRead(**{key:getattr(row,key) for key in AddonHistoryRead.model_fields if hasattr(row,key)}))
    references = [str(order_id),receipt.invoice_no] + [str(row.id) for row in receipt.payments] + [str(x) for x in session_ids]
    references += [str(row.tender_correction_id) for row in receipt.payments if row.tender_correction_id]
    return ReceiptInvestigationRead(receipt=receipt,participant_intervals=intervals,participant_charges=charges,addons=addons,
        shop_timezone=await company_timezone(session, tenant.company_id),
        audit_source_references=references,
        historical_evidence_note="Only retained source receipts are shown. Missing older participant/add-on evidence is not reconstructed from today's catalogue or account profiles. Audit links require the separate protected Audit unlock.")


@router.post(
    "/orders",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an order (POS billing entry point)",
)
async def create_order(
    payload: OrderCreate,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.write")),
) -> OrderRead:
    if payload.table_id is not None:
        # A table round crosses both the Tables and POS domains. Requiring
        # both permissions prevents a POS-only cashier from impersonating a
        # waiter and prevents a Tables-only role from creating billable rows.
        await require_permission(session, tenant, "tables.write")
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return OrderRead.model_validate(existing_response["body"])

    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required for POS writes")
    if not payload.lines:
        raise BusinessRuleError("order must have at least one line")
    if tenant.branch_id is None:
        raise BusinessRuleError("token has no branch_id")
    _validate_client_line_ids(payload.lines)

    branch = await session.get(Branch, tenant.branch_id)
    if not branch:
        raise NotFoundError("branch not found")
    table: Table | None = None
    if payload.table_id is not None:
        # Lock the table before checking for an unfinished ticket. This makes
        # two simultaneous devices serialize instead of creating duplicates.
        table = (
            await session.execute(
                select(Table).where(Table.id == payload.table_id).with_for_update()
            )
        ).scalar_one_or_none()
        if not table:
            raise NotFoundError("table not found")
        floor = await session.get(Floor, table.floor_id)
        if not floor or floor.branch_id != tenant.branch_id:
            raise NotFoundError("table not found")
        existing_table_order = (
            await session.execute(
                select(Order.id)
                .where(
                    Order.company_id == tenant.company_id,
                    Order.branch_id == tenant.branch_id,
                    Order.table_id == payload.table_id,
                    Order.status.in_(("open", "held")),
                )
                .limit(1)
            )
        ).scalar_one_or_none()
        if existing_table_order is not None:
            raise BusinessRuleError(
                "This table already has an unfinished order. Open that order instead."
            )
    shift = (
        await session.execute(select(Shift).where(Shift.id == payload.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="creating an order",
    )
    # The shift opener is retained for drawer attribution, not as an exclusive
    # lease on sales. Any actor who passed ``pos.write`` may create their own
    # bill on this exact open branch/terminal shift. An unpublished direct draft
    # remains creator-only below so another login cannot guess or alter a
    # partially captured device cart.

    branch_state = branch.state_code or "32"
    delivery_via = payload.delivery_via if payload.type == "delivery" else None
    if payload.type == "delivery" and delivery_via is None:
        delivery_via = "inhouse"
    customer_directory_revision: int | None = None
    if payload.customer_phone:
        _, directory_fence = await lock_customer_directory(
            session,
            company_id=tenant.company_id,
            captured_revision=payload.customer_directory_revision,
            captured_company_id=payload.customer_directory_company_id,
        )
        customer_directory_revision = directory_fence.revision_to_persist
    place_of_supply = (
        payload.place_of_supply_state_code
        or (payload.customer_state_code if payload.type == "delivery" else None)
        or branch_state
    )

    # 1. Price the order with the India tax engine.
    pricing = OrderPricingService(session)
    priced = await pricing.price_order(
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        customer_phone=payload.customer_phone,
        place_of_supply_state_code=place_of_supply,
        delivery_via=delivery_via,
        line_requests=[_pricing_line_request(line) for line in payload.lines],
    )
    kitchen_item_ids = await _kitchen_item_ids(
        session,
        company_id=tenant.company_id,
        menu_item_ids=[line.menu_item_id for line in payload.lines],
    )

    # 2. Insert an unpaid order. Invoice identity, stock consumption, and
    # loyalty are all finalized atomically when the last payment succeeds.
    opened_at = datetime.now(timezone.utc)
    is_table_round = payload.table_id is not None
    order = Order(
        id=uuid4(),
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        shift_id=payload.shift_id,
        opened_by=tenant.user_id,
        table_id=payload.table_id,
        type=payload.type,
        delivery_via=delivery_via,
        status="open",
        opened_at=opened_at,
        subtotal_minor=priced.subtotal_taxable_minor,
        cgst_minor=priced.cgst_minor,
        sgst_minor=priced.sgst_minor,
        igst_minor=priced.igst_minor,
        cess_minor=priced.cess_minor,
        discount_minor=priced.discount_minor,
        tax_minor=priced.cgst_minor + priced.sgst_minor + priced.igst_minor + priced.cess_minor,
        round_off_minor=priced.round_off_minor,
        total_minor=priced.total_minor,
        idempotency_key=idempotency_key,
        invoice_no=None,
        fiscal_year=None,
        place_of_supply_state_code=place_of_supply,
        customer_name=payload.customer_name,
        customer_phone=payload.customer_phone,
        customer_directory_revision=customer_directory_revision,
        customer_gstin=payload.customer_gstin.upper() if payload.customer_gstin else None,
        customer_address=payload.customer_address,
        customer_state_code=payload.customer_state_code,
        notes=payload.notes,
        kitchen_state="received" if is_table_round and kitchen_item_ids else None,
    )
    session.add(order)
    await session.flush()

    # 3. Insert priced order lines.
    order_lines: list[OrderLine] = []
    for requested_line, priced_line in zip(payload.lines, priced.lines, strict=True):
        ol = OrderLine(
            id=uuid4(),
            order_id=order.id,
            client_line_id=requested_line.client_line_id,
            menu_item_id=priced_line.menu_item_id,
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
            modifiers=([snapshot.as_dict() for snapshot in priced_line.modifier_snapshots] or None),
            qty=priced_line.qty,
            unit_price_minor=priced_line.unit_inclusive_minor,
            line_total_minor=priced_line.line_inclusive_minor,
            discount_minor=priced_line.discount_minor,
            hsn_or_sac=priced_line.hsn_or_sac,
            tax_rate=float(priced_line.tax_rate),
            taxable_value_minor=priced_line.taxable_value_minor,
            cgst_minor=priced_line.cgst_minor,
            sgst_minor=priced_line.sgst_minor,
            igst_minor=priced_line.igst_minor,
            cess_minor=priced_line.cess_minor,
            note=requested_line.note,
            kitchen_status="queued",
            kitchen_released_at=(
                opened_at
                if is_table_round and priced_line.menu_item_id in kitchen_item_ids
                else None
            ),
            kitchen_round_no=(
                1 if is_table_round and priced_line.menu_item_id in kitchen_item_ids else None
            ),
            created_at=opened_at,
        )
        session.add(ol)
        order_lines.append(ol)

    if table and table.status == "available":
        table.status = "occupied"

    await session.flush()
    await session.refresh(order, attribute_names=["checkout_version"])
    response = await _build_order_read(session, order)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


class OrderLinesAppend(BaseModel):
    expected_checkout_version: int = Field(ge=1)
    lines: list[OrderLineCreate] = Field(min_length=1, max_length=100)


@router.post("/orders/{order_id}/lines", response_model=OrderRead)
async def add_order_lines(
    order_id: UUID,
    payload: OrderLinesAppend,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("tables.write", "pos.write")),
) -> OrderRead:
    """Append lines to an order that hasn't been paid yet.

    Used only by Tables to release a later dine-in round. Once a bill is held,
    its contents are immutable and POS may only claim and settle it.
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
        return OrderRead.model_validate(existing_response["body"])

    _validate_client_line_ids(payload.lines)

    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="adding items to an order",
    )
    _require_private_direct_draft_creator(
        order,
        tenant,
        operation="edited",
    )
    if order.status != "open":
        if order.status == "held":
            raise BusinessRuleError(
                "This bill has already been sent to POS and its items are locked. "
                "Finish or void it from POS."
            )
        raise BusinessRuleError(f"cannot add lines to an order in status={order.status}")
    if order.table_id is None:
        raise BusinessRuleError(
            "Only an open table bill accepts another service round. Start a new "
            "direct POS bill instead."
        )
    _require_checkout_version(
        order,
        payload.expected_checkout_version,
        operation="adding this table round",
    )
    await guard_checkout_relevant_mutation(
        session,
        order=order,
        operation="add items to this order",
    )
    await _reject_persisted_client_line_ids(
        session,
        order_id=order.id,
        lines=payload.lines,
    )
    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="adding items to an order",
    )
    pricing = OrderPricingService(session)
    priced = await pricing.price_order(
        company_id=tenant.company_id,
        branch_id=order.branch_id,
        customer_id=order.customer_id,
        customer_phone=order.customer_phone,
        place_of_supply_state_code=order.place_of_supply_state_code,
        delivery_via=order.delivery_via,
        line_requests=[_pricing_line_request(line) for line in payload.lines],
    )
    kitchen_item_ids = await _kitchen_item_ids(
        session,
        company_id=tenant.company_id,
        menu_item_ids=[line.menu_item_id for line in payload.lines],
    )
    if kitchen_item_ids:
        await _materialize_legacy_kitchen_line_state(session, order)
    release_round = (
        int(
            (
                await session.execute(
                    select(func.coalesce(func.max(OrderLine.kitchen_round_no), 0)).where(
                        OrderLine.order_id == order.id
                    )
                )
            ).scalar_one()
            or 0
        )
        + 1
    )
    released_at = datetime.now(timezone.utc)
    for requested_line, priced_line in zip(payload.lines, priced.lines, strict=True):
        session.add(
            OrderLine(
                id=uuid4(),
                order_id=order.id,
                client_line_id=requested_line.client_line_id,
                menu_item_id=priced_line.menu_item_id,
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
                modifiers=(
                    [snapshot.as_dict() for snapshot in priced_line.modifier_snapshots] or None
                ),
                qty=priced_line.qty,
                unit_price_minor=priced_line.unit_inclusive_minor,
                line_total_minor=priced_line.line_inclusive_minor,
                discount_minor=priced_line.discount_minor,
                hsn_or_sac=priced_line.hsn_or_sac,
                tax_rate=float(priced_line.tax_rate),
                taxable_value_minor=priced_line.taxable_value_minor,
                cgst_minor=priced_line.cgst_minor,
                sgst_minor=priced_line.sgst_minor,
                igst_minor=priced_line.igst_minor,
                cess_minor=priced_line.cess_minor,
                note=requested_line.note,
                kitchen_status="queued",
                kitchen_released_at=(
                    released_at if priced_line.menu_item_id in kitchen_item_ids else None
                ),
                kitchen_round_no=(
                    release_round if priced_line.menu_item_id in kitchen_item_ids else None
                ),
                created_at=released_at,
            )
        )

    if kitchen_item_ids:
        # A late kitchen item must become visible again even if the prior
        # batch for this ticket had already reached ready/served.
        order.kitchen_state = "received"
        order.kitchen_ready_at = None
    await session.flush()

    await _reaggregate_active_order_lines(
        session,
        order=order,
        company_id=tenant.company_id,
    )

    if order.table_id is not None:
        table = await session.get(Table, order.table_id)
        if table and table.status == "available":
            table.status = "occupied"

    await session.flush()
    await session.refresh(order, attribute_names=["checkout_version"])
    response = await _build_order_read(session, order)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


@router.patch("/orders/{order_id}/customer", response_model=OrderRead)
async def attach_order_customer(
    order_id: UUID,
    payload: OrderCustomerUpdate,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.write")),
) -> OrderRead:
    """Attach a customer/member and deterministically reprice an unpaid bill.

    This is the POS handoff step for Tables and Gaming/Shisha orders, whose
    operational originator may not know the final paying customer. Any actor
    with ``pos.write`` may complete that shared handoff on the exact open shift.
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
        return OrderRead.model_validate(existing_response["body"])

    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="attaching a customer to an order",
    )
    _require_private_direct_draft_creator(
        order,
        tenant,
        operation="changed",
    )
    if order.status not in ("open", "held"):
        raise BusinessRuleError(f"cannot change the customer on an order in status={order.status}")
    _require_settlement_metadata_version(
        order,
        payload.expected_checkout_version,
        operation="changing its customer",
    )
    await guard_checkout_relevant_mutation(
        session,
        order=order,
        operation="change the customer on this order",
    )
    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="attaching a customer to an order",
    )
    if await _paid_total(session, order.id):
        raise BusinessRuleError("cannot change the customer after a payment was recorded")

    previous_phone = (order.customer_phone or "").strip() or None
    order.customer_name = payload.customer_name
    order.customer_phone = payload.customer_phone
    if payload.customer_phone:
        _, directory_fence = await lock_customer_directory(
            session,
            company_id=tenant.company_id,
            captured_revision=payload.customer_directory_revision,
            captured_company_id=payload.customer_directory_company_id,
        )
        order.customer_directory_revision = directory_fence.revision_to_persist
        order.customer_id = (
            (
                await session.execute(
                    select(Customer.id).where(
                        Customer.company_id == tenant.company_id,
                        Customer.phone == payload.customer_phone,
                        Customer.deleted_at.is_(None),
                    )
                )
            ).scalar_one_or_none()
            if directory_fence.allows_identity_mutation
            else None
        )
    else:
        order.customer_id = None
        order.customer_directory_revision = None
    if order.customer_phone != previous_phone:
        await _reprice_unpaid_order_for_customer(
            session,
            order=order,
            company_id=tenant.company_id,
        )
    await session.flush()
    await session.refresh(order, attribute_names=["checkout_version"])
    response = await _build_order_read(session, order)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


@router.patch("/orders/{order_id}/discount", response_model=OrderRead)
async def apply_order_discount(
    order_id: UUID,
    payload: OrderDiscountUpdate,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.write")),
) -> OrderRead:
    """Set (or clear) a cashier-entered custom discount on an unpaid bill.

    This company is GST-unregistered, so there is no proportional tax
    recalculation here — the amount is knocked straight off the final total,
    same as an unregistered business would do on a plain cash memo.
    """
    # Manual discounts are discretionary money reductions. Every non-zero
    # value therefore needs the existing high-trust permission; there is no
    # implicit cashier allowance. Clearing a discount remains available to
    # the shift opener with the route's normal pos.write permission.
    if payload.manual_discount_minor > 0:
        await require_permission(session, tenant, "pos.discount.large")

    # Authorisation deliberately precedes reservation. A denied request must
    # not consume an idempotency key that an authorised owner may later use.
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return OrderRead.model_validate(existing_response["body"])

    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="applying a discount to an order",
    )
    await reject_gaming_void_financial_mutation(session, order)
    _require_private_direct_draft_creator(
        order,
        tenant,
        operation="discounted",
    )
    if order.status not in ("open", "held"):
        raise BusinessRuleError(f"cannot change the discount on an order in status={order.status}")
    _require_settlement_metadata_version(
        order,
        payload.expected_checkout_version,
        operation="changing its discount",
    )
    await guard_checkout_relevant_mutation(
        session,
        order=order,
        operation="change the discount on this order",
    )
    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="applying a discount to an order",
    )
    if await _paid_total(session, order.id):
        raise BusinessRuleError("cannot change the discount after a payment was recorded")

    previous_manual = int(order.manual_discount_minor or 0)
    previous_points_minor = int(order.points_redeemed_minor or 0)
    line_discount_only = int(order.discount_minor or 0) - previous_manual - previous_points_minor
    pre_reduction_total = int(order.total_minor or 0) + previous_manual + previous_points_minor
    new_manual = payload.manual_discount_minor
    if new_manual > pre_reduction_total:
        raise BusinessRuleError("discount cannot exceed the order total")

    order.manual_discount_minor = new_manual
    remaining_after_manual = pre_reduction_total - new_manual

    # A points redemption already on this bill must be re-clamped against
    # whatever room the new discount leaves — it can shrink, never grow,
    # from what was previously reserved.
    points_result = await reprice_existing_points_redemption(
        session,
        order=order,
        company_id=tenant.company_id,
        remaining_minor=remaining_after_manual,
    )
    order.points_redeemed_minor = points_result.amount_minor
    order.discount_minor = line_discount_only + new_manual + points_result.amount_minor
    order.total_minor = remaining_after_manual - points_result.amount_minor

    await session.flush()
    await session.refresh(order, attribute_names=["checkout_version"])
    response = await _build_order_read(session, order)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


@router.patch("/orders/{order_id}/points", response_model=OrderRead)
async def redeem_points(
    order_id: UUID,
    payload: OrderPointsRedemptionUpdate,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.write")),
) -> OrderRead:
    """Set (or clear) how many loyalty points a customer spends on this bill.

    Points convert to playtime value at a fixed rate (see
    app/services/pos/points.py) and come straight off the total, same as the
    manual discount above. Requires a customer already attached to the order
    — points belong to the order's attached customer, never an anonymous bill.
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
        return OrderRead.model_validate(existing_response["body"])

    # Company is always the first row lock for revision-aware loyalty writes.
    # The idempotent response check above deliberately precedes this/current-
    # revision validation so a response-loss retry can replay its exact result.
    loyalty_program = await load_loyalty_program(
        session, company_id=tenant.company_id, company_lock="share"
    )
    # Removing an already accepted reservation remains possible after a
    # publication; applying/changing economic value requires an exact revision.
    if payload.points > 0:
        require_expected_revision(loyalty_program, payload.expected_program_revision)

    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="redeeming points on an order",
    )
    _require_private_direct_draft_creator(
        order,
        tenant,
        operation="changed",
    )
    if order.status not in ("open", "held"):
        raise BusinessRuleError(f"cannot change points on an order in status={order.status}")
    _require_settlement_metadata_version(
        order,
        payload.expected_checkout_version,
        operation="changing its points redemption",
    )
    await guard_checkout_relevant_mutation(
        session,
        order=order,
        operation="change points redemption on this order",
    )
    if order.customer_id is None and not order.customer_phone:
        raise BusinessRuleError("attach a customer to this order before redeeming points")
    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="redeeming points on an order",
    )
    if await _paid_total(session, order.id):
        raise BusinessRuleError("cannot change points redemption after a payment was recorded")

    previous_manual = int(order.manual_discount_minor or 0)
    previous_points_minor = int(order.points_redeemed_minor or 0)
    line_discount_only = int(order.discount_minor or 0) - previous_manual - previous_points_minor
    remaining_after_manual = int(order.total_minor or 0) + previous_points_minor

    max_points_for_bill = minor_to_points(
        remaining_after_manual, loyalty_program.rules
    )
    if payload.points > max_points_for_bill:
        raise BusinessRuleError(
            f"This bill can only absorb {max_points_for_bill} points "
            f"({remaining_after_manual / 100:.2f})."
        )

    points_result = await reserve_points_redemption(
        session,
        order=order,
        company_id=tenant.company_id,
        requested_points=payload.points,
        at=datetime.now(timezone.utc),
        program=loyalty_program,
    )
    if points_result.points_spent < payload.points:
        raise BusinessRuleError("Not enough points available on this customer's balance.")

    order.points_redeemed_minor = points_result.amount_minor
    order.discount_minor = line_discount_only + previous_manual + points_result.amount_minor
    order.total_minor = remaining_after_manual - points_result.amount_minor

    await session.flush()
    await session.refresh(order, attribute_names=["checkout_version"])
    response = await _build_order_read(session, order)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


class OrderRewardRedemptionUpdate(BaseModel):
    reward_key: str
    expected_checkout_version: int | None = Field(default=None, ge=1)
    expected_program_revision: int | None = Field(default=None, ge=0, strict=True)


@router.patch("/orders/{order_id}/reward", response_model=OrderRead)
async def redeem_reward(
    order_id: UUID,
    payload: OrderRewardRedemptionUpdate,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.write")),
) -> OrderRead:
    """Redeem a named REWARD_CATALOG item (see app/services/pos/points.py) —
    a fixed points cost for a fixed discount value, gated by the customer's
    gaming rank. All-or-nothing, unlike the generic points endpoint above.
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
        return OrderRead.model_validate(existing_response["body"])

    loyalty_program = await load_loyalty_program(
        session, company_id=tenant.company_id, company_lock="share"
    )
    require_expected_revision(loyalty_program, payload.expected_program_revision)

    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="redeeming a reward on an order",
    )
    _require_private_direct_draft_creator(
        order,
        tenant,
        operation="changed",
    )
    if order.status not in ("open", "held"):
        raise BusinessRuleError(f"cannot change a reward on an order in status={order.status}")
    _require_settlement_metadata_version(
        order,
        payload.expected_checkout_version,
        operation="changing its reward redemption",
    )
    await guard_checkout_relevant_mutation(
        session,
        order=order,
        operation="change reward redemption on this order",
    )
    if order.customer_id is None and not order.customer_phone:
        raise BusinessRuleError("attach a customer to this order before redeeming a reward")
    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="redeeming a reward on an order",
    )
    if await _paid_total(session, order.id):
        raise BusinessRuleError("cannot change reward redemption after a payment was recorded")

    previous_manual = int(order.manual_discount_minor or 0)
    previous_points_minor = int(order.points_redeemed_minor or 0)
    line_discount_only = int(order.discount_minor or 0) - previous_manual - previous_points_minor
    remaining_after_manual = int(order.total_minor or 0) + previous_points_minor

    # reserve_catalog_reward_redemption checks the reward's value against
    # order.total_minor as "remaining bill room" — same convention the manual
    # discount / generic points paths use, so set it to the post-manual-
    # discount remainder (pre-existing-points-redemption) before calling it.
    order.total_minor = remaining_after_manual
    customer = await resolve_order_customer(
        session, order=order, company_id=tenant.company_id, for_update=False
    )
    if customer is None:
        raise BusinessRuleError("attach a customer to this order before redeeming a reward")
    awarded_keys = set(
        (
            await session.execute(
                select(CustomerGamingRankAward.rank_key).where(
                    CustomerGamingRankAward.company_id == tenant.company_id,
                    CustomerGamingRankAward.customer_id == customer.id,
                )
            )
        ).scalars().all()
    )
    awarded_rank_key = next(
        (
            rank.key for rank in reversed(loyalty_program.rules.ranks)
            if rank.key in awarded_keys
        ),
        "rookie",
    )
    points_result = await reserve_catalog_reward_redemption(
        session,
        order=order,
        company_id=tenant.company_id,
        reward_key=payload.reward_key,
        at=datetime.now(timezone.utc),
        program=loyalty_program,
        awarded_rank_key=awarded_rank_key,
    )

    order.points_redeemed_minor = points_result.amount_minor
    order.discount_minor = line_discount_only + previous_manual + points_result.amount_minor
    order.total_minor = remaining_after_manual - points_result.amount_minor

    await session.flush()
    await session.refresh(order, attribute_names=["checkout_version"])
    response = await _build_order_read(session, order)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


class SendOrderToPosRequest(BaseModel):
    expected_checkout_version: int = Field(ge=1)


class HoldDirectOrderForCheckoutRequest(BaseModel):
    expected_checkout_version: int = Field(ge=1)
    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        clean = value.strip()
        if len(clean) < 3:
            raise ValueError("reason must contain at least 3 characters")
        return clean


class PublishDirectCheckoutClaimRequest(BaseModel):
    expected_checkout_version: int = Field(ge=1)


class VoidOrderLineRequest(BaseModel):
    expected_checkout_version: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=500)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        clean = value.strip()
        if not clean:
            raise ValueError("reason must not be blank")
        if clean in _LEGACY_VOID_REASONS:
            raise ValueError("reason is reserved for migrated legacy records")
        return clean


async def _reject_generic_gaming_bill_void(session, *, order_id: UUID) -> None:
    """Keep every Gaming source/retained bill on its reviewed Void route."""

    linked = (
        await session.execute(
            select(GamingSession.id)
            .where(
                or_(
                    GamingSession.order_id == order_id,
                    GamingSession.retained_addon_order_id == order_id,
                )
            )
            .limit(1)
            .with_for_update()
        )
    ).scalar_one_or_none()
    receipt = (
        await session.execute(
            select(GamingVoidReceipt.id).where(
                or_(
                    GamingVoidReceipt.source_order_id == order_id,
                    GamingVoidReceipt.retained_order_id == order_id,
                )
            ).limit(1)
        )
    ).scalar_one_or_none()
    if linked is not None or receipt is not None:
        raise BusinessRuleError(
            "This bill belongs to a Gaming Void review. Open its Gaming session; "
            "generic order and line Void actions are disabled."
        )


@router.post("/orders/{order_id}/lines/{line_id}/void", response_model=OrderRead)
async def void_order_line(
    order_id: UUID,
    line_id: UUID,
    payload: VoidOrderLineRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("tables.write", "pos.void")),
) -> OrderRead:
    """Reasoned whole-line cancellation for an open table bill.

    Released work remains a KDS cancellation until kitchen acknowledges it.
    Quantities are never partially rewritten: a smaller replacement is a new
    stable line action, keeping the original preparation evidence intact.
    """
    if tenant.terminal_id is None or tenant.branch_id is None:
        raise BusinessRuleError(
            "Select this tablet's branch and POS terminal before editing Tables."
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
        return OrderRead.model_validate(existing_response["body"])

    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="cancelling a table item",
    )
    await _reject_generic_gaming_bill_void(session, order_id=order.id)
    if order.status != "open" or order.table_id is None:
        if order.status == "held":
            raise BusinessRuleError(
                "This bill is already frozen in POS. Void the whole bill there or "
                "finish payment; individual items can no longer change."
            )
        raise BusinessRuleError("Only an open table bill can cancel an item.")
    _require_checkout_version(
        order,
        payload.expected_checkout_version,
        operation="cancelling this item",
    )
    await guard_checkout_relevant_mutation(
        session,
        order=order,
        operation="cancel this table item",
    )
    line = (
        await session.execute(
            select(OrderLine)
            .where(OrderLine.id == line_id, OrderLine.order_id == order.id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if line is None:
        raise NotFoundError("This item is no longer part of the table bill.")

    if line.voided_at is not None:
        if (line.void_reason or "").strip() != payload.reason:
            raise BusinessRuleError(
                "This item was already cancelled with a different reason. Reload the bill."
            )
        response = await _build_order_read(session, order)
        await store_response(
            session,
            key=idempotency_key,
            status_code=status.HTTP_200_OK,
            body=response.model_dump(mode="json"),
        )
        return response

    if line.kitchen_released_at is not None:
        await _materialize_legacy_kitchen_line_state(session, order)
        if (line.kitchen_status or "queued") == "served":
            raise BusinessRuleError(
                "Kitchen already marked this item served, so it cannot be cancelled. "
                "Use the protected refund workflow after billing if money must be returned."
            )

    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id))
    ).scalar_one_or_none()
    require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="cancelling a table item",
    )
    active_count = int(
        (
            await session.execute(
                select(func.count(OrderLine.id)).where(
                    OrderLine.order_id == order.id,
                    OrderLine.voided_at.is_(None),
                )
            )
        ).scalar_one()
        or 0
    )
    if active_count <= 1:
        raise BusinessRuleError(
            "This is the last active item. Void the whole bill with a reason instead "
            "of leaving an empty live table bill."
        )

    now = datetime.now(timezone.utc)
    line.voided_at = now
    line.voided_by = tenant.user_id
    line.void_reason = payload.reason
    line.kitchen_void_acknowledged_at = None
    line.kitchen_void_acknowledged_by = None
    await session.flush()
    await _reaggregate_active_order_lines(
        session,
        order=order,
        company_id=tenant.company_id,
    )
    await session.flush()
    await session.refresh(order, attribute_names=["checkout_version"])
    response = await _build_order_read(session, order)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


@router.patch("/orders/{order_id}/send-to-pos", response_model=OrderRead)
async def send_order_to_pos(
    order_id: UUID,
    payload: SendOrderToPosRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("tables.write", "pos.write")),
) -> OrderRead:
    """Freeze one current table-bill snapshot into the POS held queue."""
    if tenant.terminal_id is None:
        raise BusinessRuleError("Select this tablet's POS terminal first.")
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return OrderRead.model_validate(existing_response["body"])

    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="sending an order to POS",
    )
    if order.status != "open":
        if order.status == "held":
            raise BusinessRuleError(
                "This table bill is already waiting in POS. Select it there to bill."
            )
        raise BusinessRuleError(f"cannot send an order in status={order.status} to POS")
    if order.table_id is None:
        raise BusinessRuleError("Only a table bill can use Send to POS.")
    _require_checkout_version(
        order,
        payload.expected_checkout_version,
        operation="sending it to POS",
    )
    await guard_checkout_relevant_mutation(
        session,
        order=order,
        operation="send this order to POS",
    )
    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="sending an order to POS",
    )
    has_lines = (
        await session.execute(
            select(func.count())
            .select_from(OrderLine)
            .where(OrderLine.order_id == order.id)
            .where(OrderLine.voided_at.is_(None))
        )
    ).scalar_one()
    if not has_lines:
        raise BusinessRuleError("order has no items")
    order.status = "held"
    order.held_at = datetime.now(timezone.utc)
    await session.flush()
    response = await _build_order_read(session, order)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/orders/{order_id}/publish-checkout-claim",
    response_model=CheckoutClaimRead,
    status_code=status.HTTP_201_CREATED,
)
async def publish_direct_order_checkout_claim(
    order_id: UUID,
    payload: PublishDirectCheckoutClaimRequest,
    session: SessionDep,
    request: Request,
    response: Response,
    checkout_client_instance: Annotated[
        UUID,
        Header(alias="X-Checkout-Client-Instance"),
    ],
    tenant: TenantContext = Depends(requires("pos.write")),
) -> CheckoutClaimRead:
    """Atomically publish one private direct draft and lease its checkout.

    The required idempotency key is validated but its response is deliberately
    not put in the general idempotency table: that would persist the raw claim
    bearer. A response-loss retry is instead identified by the installation-
    bound claim plus the single database version bump from ``open`` to
    ``held``. Any intervening bill edit changes the version and fails closed.
    """
    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required for POS checkout")
    if tenant.branch_id is None:
        raise BusinessRuleError("token has no branch_id")
    _require_idempotency(request)

    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="publishing a direct order for checkout",
    )
    if order.table_id is not None or order.type == "session":
        raise BusinessRuleError("Only a table-less direct POS order can be published for checkout.")
    _require_private_direct_draft_creator(
        order,
        tenant,
        operation="published for checkout",
    )
    if order.status not in {"open", "held"}:
        raise BusinessRuleError(f"cannot publish an order in status={order.status} for checkout")

    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="publishing a direct order for checkout",
    )
    paid_minor = await _paid_total(session, order.id)
    if (
        paid_minor != 0
        or int(order.total_minor or 0) < 0
        or order.invoice_no is not None
        or order.invoice_issued_at is not None
        or order.closed_at is not None
    ):
        raise BusinessRuleError(
            "This direct order has payment or finalization evidence. Reconcile it "
            "before collecting money."
        )
    await _require_active_order_lines(
        session,
        order.id,
        operation="published for checkout",
    )

    current_version = max(1, int(order.checkout_version or 1))
    if order.status == "open":
        _require_checkout_version(
            order,
            payload.expected_checkout_version,
            operation="publishing it for checkout",
        )
        order.status = "held"
        order.held_at = datetime.now(timezone.utc)
        await session.flush()
        await session.refresh(order, attribute_names=["checkout_version"])
    else:
        if order.held_at is None:
            raise BusinessRuleError(
                "This held order is missing its handoff time. Reconcile it before checkout."
            )
        if current_version != payload.expected_checkout_version + 1:
            raise BusinessRuleError(
                "This bill changed after checkout publication. Reload it and review "
                "the latest items before trying again.",
                details={
                    "expected_checkout_version": payload.expected_checkout_version,
                    "current_checkout_version": current_version,
                },
            )

    grant = await acquire_checkout_claim(
        session,
        order=order,
        claimant_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
        paid_minor=paid_minor,
        client_instance_id=checkout_client_instance,
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return _checkout_claim_read(grant)


@router.patch(
    "/orders/{order_id}/hold-for-checkout",
    response_model=OrderRead,
)
async def hold_direct_order_for_checkout(
    order_id: UUID,
    payload: HoldDirectOrderForCheckoutRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.write")),
) -> OrderRead:
    """Move a legacy direct draft into the claim-protected checkout queue.

    This is a protected-owner recovery action for an ``open`` direct order
    orphaned by an older client. New clients publish and claim atomically. The
    Order update and semantic recovery row are append-only audited together.
    """
    if not tenant.protected_access:
        raise ForbiddenError("Only a protected owner can recover a direct order into checkout.")
    if tenant.terminal_id is None:
        raise BusinessRuleError("Select this tablet's POS terminal first.")
    if tenant.branch_id is None:
        raise BusinessRuleError("This account has no branch assigned.")

    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return OrderRead.model_validate(existing_response["body"])

    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="recovering a direct order into checkout",
    )
    if order.table_id is not None or order.type == "session":
        raise BusinessRuleError("Only a table-less direct POS order can use checkout recovery.")
    if order.status != "open":
        raise BusinessRuleError(f"cannot recover an order in status={order.status} into checkout")
    _require_checkout_version(
        order,
        payload.expected_checkout_version,
        operation="recovering it into checkout",
    )

    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="recovering a direct order into checkout",
    )
    paid_minor = await _paid_total(session, order.id)
    if (
        paid_minor != 0
        or int(order.total_minor or 0) < 0
        or order.invoice_no is not None
        or order.invoice_issued_at is not None
        or order.closed_at is not None
    ):
        raise BusinessRuleError(
            "This order has payment or finalization evidence and cannot be moved "
            "into checkout. Reconcile it before collecting money."
        )
    await _require_active_order_lines(
        session,
        order.id,
        operation="moved into checkout",
    )

    previous_version = max(1, int(order.checkout_version or 1))
    held_at = datetime.now(timezone.utc)
    order.status = "held"
    order.held_at = held_at
    await session.flush()
    await session.refresh(order, attribute_names=["checkout_version"])
    session.add(
        AuditLog(
            actor_user_id=tenant.user_id,
            company_id=tenant.company_id,
            action="pos_direct_order_hold_for_checkout",
            entity_type="Order",
            entity_id=str(order.id),
            before={
                "status": "open",
                "checkout_version": previous_version,
            },
            after={
                "status": "held",
                "held_at": held_at.isoformat(),
                "checkout_version": int(order.checkout_version),
                "idempotency_key": idempotency_key,
            },
            terminal_id=tenant.terminal_id,
            reason=payload.reason,
        )
    )
    await session.flush()

    response = await _build_order_read(session, order)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


@router.get("/table-orders/active", response_model=list[OrderRead])
async def list_active_table_orders(
    session: SessionDep,
    tenant: TenantContext = Depends(requires("tables.read")),
) -> list[OrderRead]:
    """Return editable and at-POS table bills for this exact till scope.

    ``status=open`` is still editable in Tables. ``status=held`` is returned
    read-only so an occupied table never becomes an unexplained dead end after
    handoff to the cashier.
    """
    if tenant.branch_id is None or tenant.terminal_id is None:
        raise BusinessRuleError(
            "Select this tablet's branch and POS terminal before opening Tables."
        )
    orders = (
        (
            await session.execute(
                select(Order)
                .where(
                    Order.company_id == tenant.company_id,
                    Order.branch_id == tenant.branch_id,
                    Order.terminal_id == tenant.terminal_id,
                    Order.table_id.is_not(None),
                    Order.status.in_(("open", "held")),
                )
                .order_by(Order.opened_at, Order.id)
            )
        )
        .scalars()
        .all()
    )
    return [await _build_order_read(session, order) for order in orders]


@router.post(
    "/orders/{order_id}/checkout-claim",
    response_model=CheckoutClaimRead,
    status_code=status.HTTP_201_CREATED,
)
async def claim_order_for_checkout(
    order_id: UUID,
    session: SessionDep,
    response: Response,
    tenant: TenantContext = Depends(requires("pos.write")),
    checkout_client_instance: Annotated[
        UUID | None,
        Header(alias="X-Checkout-Client-Instance"),
    ] = None,
) -> CheckoutClaimRead:
    """Lease one shared held bill to the current cashier, terminal and client.

    The order lock is the serialization point for claim, payment, repricing,
    void, and finalization.  A second request cannot observe or overwrite a
    half-created claim.
    """
    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required for POS checkout")
    if tenant.branch_id is None:
        raise BusinessRuleError("token has no branch_id")
    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="claiming an order for checkout",
    )
    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="claiming an order for checkout",
    )
    paid_minor = await _paid_total(session, order.id)
    grant = await acquire_checkout_claim(
        session,
        order=order,
        claimant_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
        paid_minor=paid_minor,
        client_instance_id=checkout_client_instance,
    )
    # The body carries a short-lived bearer credential.  Browsers, reverse
    # proxies, and diagnostic caches must never retain it.
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return _checkout_claim_read(grant)


@router.delete(
    "/orders/{order_id}/checkout-claim",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def unclaim_order_checkout(
    order_id: UUID,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.write")),
    checkout_claim_token: Annotated[
        str | None,
        Header(alias="X-Checkout-Claim"),
    ] = None,
) -> None:
    """Release the current cashier's lease when they leave checkout."""
    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required for POS checkout")
    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="releasing an order checkout claim",
    )
    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_operational_shift_scope(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="releasing an order checkout claim",
    )
    await release_checkout_claim(
        session,
        order=order,
        claimant_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
        token=checkout_claim_token,
    )


class VoidOrderRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=500)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        clean = value.strip()
        if not clean:
            raise ValueError("reason must not be blank")
        if clean in _LEGACY_VOID_REASONS:
            raise ValueError("reason is reserved for migrated legacy records")
        return clean


class GamingOrderVoidRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    reason: str = Field(min_length=1, max_length=500)
    expected_order_status: Literal["held"]
    expected_checkout_version: int = Field(ge=1, strict=True)
    expected_order_total_minor: int = Field(ge=0, strict=True)
    expected_session_status: Literal["ended"]
    expected_billing_revision: int = Field(ge=0, strict=True)
    expected_participant_revision: int = Field(ge=0, strict=True)
    expected_amount_minor: int = Field(ge=0, strict=True)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        clean = value.strip()
        if not clean:
            raise ValueError("reason must not be blank")
        return clean


class GamingOrderVoidRead(BaseModel):
    receipt_id: UUID
    session_id: UUID
    source_order_id: UUID
    retained_order_id: UUID | None
    retained_total_minor: int
    retained_addon_count: int
    session_status: Literal["cancelled"]
    source_order_status: Literal["held", "void"]


@router.post(
    "/orders/{order_id}/gaming-void",
    response_model=GamingOrderVoidRead,
)
async def void_linked_gaming_charge(
    order_id: UUID,
    payload: GamingOrderVoidRequest,
    session: SessionDep,
    request: Request,
    checkout_claim_token: Annotated[
        str,
        Header(alias="X-Checkout-Claim"),
    ],
    tenant: TenantContext = Depends(requires("pos.void", "gaming.write")),
) -> GamingOrderVoidRead:
    """Owner-reviewed Void of one unpaid Gaming charge already held in POS."""

    if tenant.terminal_id is None or tenant.branch_id is None:
        raise BusinessRuleError(
            "Select the exact branch and POS terminal holding this Gaming bill."
        )
    if not has_owner_role(tenant.roles):
        raise ForbiddenError(
            "Only an Owner can void a Gaming charge after it reaches POS."
        )

    idempotency_key, request_hash = _require_idempotency(request)
    reviewed_payload = payload.model_dump(mode="json")
    durable_receipts = list(
        (
            await session.execute(
            select(GamingVoidReceipt).where(
                GamingVoidReceipt.company_id == tenant.company_id,
                or_(
                    GamingVoidReceipt.source_order_id == order_id,
                    GamingVoidReceipt.idempotency_key == idempotency_key,
                ),
            )
        )
        ).scalars().all()
    )
    if durable_receipts:
        if len(durable_receipts) != 1:
            raise IdempotencyConflict(
                "The immutable Gaming Void identity matches more than one receipt. "
                "Protected reconciliation is required; nothing was mutated.",
                details={"order_id": str(order_id)},
            )
        durable_receipt = durable_receipts[0]
        if (
            durable_receipt.mode != "linked_pos"
            or durable_receipt.source_order_id != order_id
            or durable_receipt.idempotency_key != idempotency_key
            or durable_receipt.request_hash != request_hash
            or durable_receipt.actor_user_id != tenant.user_id
            or durable_receipt.terminal_id != tenant.terminal_id
            or durable_receipt.request_payload != reviewed_payload
        ):
            raise IdempotencyConflict(
                "This Gaming charge already has a different immutable Owner Void receipt. "
                "Reload POS history; no new mutation was applied.",
                details={"order_id": str(order_id)},
            )
        return GamingOrderVoidRead.model_validate(durable_receipt.response_payload)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return GamingOrderVoidRead.model_validate(existing_response["body"])

    # Payment, checkout and this action all serialize on the Order row first.
    order = (
        await session.execute(
            select(Order)
            .where(Order.id == order_id, Order.company_id == tenant.company_id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="voiding the reviewed Gaming charge",
    )
    if order.status in {"paid", "refunded"} or order.invoice_no is not None:
        raise BusinessRuleError(
            "This Gaming bill has entered issued or settled financial history. "
            "Keep it intact and use the protected refund/reconciliation workflow."
        )
    if (
        order.status != payload.expected_order_status
        or order.status != "held"
        or int(order.checkout_version) != payload.expected_checkout_version
        or int(order.total_minor or 0) != payload.expected_order_total_minor
    ):
        raise ConflictError(
            "The held order changed after review. Refresh POS; nothing was voided."
        )

    paid_minor = await _paid_total(session, order.id)
    refunded_minor = await _refunded_total(session, order.id)
    if (
        paid_minor != 0
        or refunded_minor != 0
        or order.invoice_no is not None
        or order.invoice_issued_at is not None
        or order.irn is not None
        or int(order.tip_minor or 0) != 0
    ):
        raise BusinessRuleError(
            "This Gaming bill has payment, invoice, tip, or refund evidence. "
            "Keep it intact and use the protected refund/reconciliation workflow."
        )
    if int(order.manual_discount_minor or 0) != 0 or int(order.points_redeemed_minor or 0) != 0:
        raise BusinessRuleError(
            "This bill has a manual discount or loyalty redemption whose allocation is ambiguous. "
            "Nothing was voided."
        )

    checkout_claim = await validate_checkout_claim(
        session,
        order=order,
        claimant_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
        paid_minor=paid_minor,
        token=checkout_claim_token,
    )
    shift = (
        await session.execute(
            select(Shift)
            .where(Shift.id == order.shift_id, Shift.company_id == tenant.company_id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="voiding the reviewed Gaming charge",
    )

    gaming_session = (
        await session.execute(
            select(GamingSession)
            .where(
                GamingSession.id == payload.session_id,
                GamingSession.company_id == tenant.company_id,
                GamingSession.order_id == order.id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if gaming_session is None:
        raise ConflictError(
            "This order is no longer linked to the reviewed Gaming session. Nothing was voided."
        )
    station = await session.get(Station, gaming_session.station_id)
    if station is None or station.company_id != tenant.company_id or station.branch_id != order.branch_id:
        raise BusinessRuleError("Gaming station and POS order scope do not match.")
    if (
        gaming_session.status != payload.expected_session_status
        or gaming_session.status != "ended"
        or int(gaming_session.billing_revision or 0) != payload.expected_billing_revision
        or int(gaming_session.participant_revision or 0) != payload.expected_participant_revision
        or gaming_session.amount_minor != payload.expected_amount_minor
    ):
        raise ConflictError(
            "The Gaming session changed after review. Refresh Gaming and POS; nothing was voided."
        )

    reservations = (
        await session.execute(
            select(MembershipBenefitReservation)
            .where(MembershipBenefitReservation.order_id == order.id)
            .with_for_update()
        )
    ).scalars().all()
    if reservations:
        raise BusinessRuleError(
            "This Gaming bill has a membership-benefit reservation. Protected allocation "
            "review is required so Gaming minutes cannot remain reserved on the add-on bill."
        )

    active_lines = (
        await session.execute(
            select(OrderLine)
            .where(OrderLine.order_id == order.id, OrderLine.voided_at.is_(None))
            .order_by(OrderLine.id)
            .with_for_update()
        )
    ).scalars().all()
    active_addons = (
        await session.execute(
            select(GamingSessionAddon)
            .where(
                GamingSessionAddon.company_id == tenant.company_id,
                GamingSessionAddon.gaming_session_id == gaming_session.id,
                GamingSessionAddon.voided_at.is_(None),
            )
            .order_by(GamingSessionAddon.created_at, GamingSessionAddon.id)
            .with_for_update()
        )
    ).scalars().all()
    require_exact_reviewed_order_aggregate(
        order=order,
        active_lines=list(active_lines),
    )
    gaming_charge_line, addon_lines, charge_snapshot = require_exact_addon_line_mapping(
        addons=list(active_addons),
        active_lines=list(active_lines),
        expected_charge_item_type={
            "hookah": "hookah",
            "streaming": "streaming",
        }.get(station.type, "gaming"),
        original_session_amount_minor=int(gaming_session.amount_minor),
    )

    original_checkout_version = int(order.checkout_version)
    original_total_minor = int(order.total_minor or 0)
    original_amount_minor = int(gaming_session.amount_minor or 0)
    now = datetime.now(timezone.utc)
    receipt_id = uuid4()

    if addon_lines:
        gaming_session.retained_addon_order_id = order.id
        gaming_session.order_id = None
        retained_order_id: UUID | None = order.id
        retained_total_minor = sum(
            int(line.line_total_minor or 0) for _addon, line in addon_lines
        )
        retained_total_minor, _retained_round_off = _round_to_rupee(
            retained_total_minor
        )
        source_status: Literal["held", "void"] = "held"
    else:
        gaming_session.order_id = None
        order.status = "void"
        order.notes = (
            f"{order.notes + ' — ' if order.notes else ''}"
            f"Gaming charge voided: {payload.reason}"
        )[:500]
        retained_order_id = None
        retained_total_minor = 0
        source_status = "void"

    gaming_session.status = "cancelled"
    gaming_session.billable_minutes = 0
    gaming_session.amount_minor = 0
    gaming_session.cancelled_at = now
    gaming_session.cancelled_by = tenant.user_id
    gaming_session.cancel_reason = payload.reason

    response = GamingOrderVoidRead(
        receipt_id=receipt_id,
        session_id=gaming_session.id,
        source_order_id=order.id,
        retained_order_id=retained_order_id,
        retained_total_minor=retained_total_minor,
        retained_addon_count=len(addon_lines),
        session_status="cancelled",
        source_order_status=source_status,
    )
    receipt = GamingVoidReceipt(
        id=receipt_id,
        company_id=tenant.company_id,
        gaming_session_id=gaming_session.id,
        source_order_id=order.id,
        retained_order_id=retained_order_id,
        gaming_charge_line_id=gaming_charge_line.id,
        charge_unit_price_minor=charge_snapshot.unit_price_minor,
        charge_line_total_minor=charge_snapshot.line_total_minor,
        charge_discount_minor=charge_snapshot.discount_minor,
        charge_taxable_value_minor=charge_snapshot.taxable_value_minor,
        charge_cgst_minor=charge_snapshot.cgst_minor,
        charge_sgst_minor=charge_snapshot.sgst_minor,
        charge_igst_minor=charge_snapshot.igst_minor,
        charge_cess_minor=charge_snapshot.cess_minor,
        actor_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
        mode="linked_pos",
        original_session_status=payload.expected_session_status,
        original_amount_minor=original_amount_minor,
        session_billing_revision=payload.expected_billing_revision,
        session_participant_revision=payload.expected_participant_revision,
        source_order_status=payload.expected_order_status,
        source_checkout_version=original_checkout_version,
        source_total_minor=original_total_minor,
        retained_total_minor=retained_total_minor,
        addon_count=len(addon_lines),
        reason=payload.reason,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        request_payload=reviewed_payload,
        response_payload=response.model_dump(mode="json"),
        voided_at=now,
    )

    # Stage the mutable financial transition before its immutable receipt
    # exists.  The receipt/line/session constraints are deferred and validate
    # the complete cohort at commit, while the immediate evidence guards can
    # never mistake this transaction's first charge void or reaggregation for
    # a later attempt to rewrite frozen evidence.
    gaming_charge_line.voided_at = now
    gaming_charge_line.voided_by = tenant.user_id
    gaming_charge_line.void_reason = payload.reason
    gaming_charge_line.kitchen_void_acknowledged_at = None
    gaming_charge_line.kitchen_void_acknowledged_by = None
    await session.flush()
    if addon_lines:
        await _reaggregate_active_order_lines(
            session,
            order=order,
            company_id=tenant.company_id,
        )
        if int(order.total_minor or 0) != retained_total_minor:
            raise BusinessRuleError(
                "The retained Gaming add-on total changed during locked review. "
                "Nothing was voided."
            )
        await session.flush()

    # SQLAlchemy has no ORM relationship between the immutable receipt and its
    # mapping rows.  Flush the FK parent explicitly, then its children.  There
    # is still one transaction and every later failure rolls all stages back.
    session.add(receipt)
    await session.flush([receipt])
    for addon, line in addon_lines:
        session.add(
            GamingVoidAddonLine(
                id=uuid4(),
                receipt_id=receipt_id,
                addon_id=addon.id,
                order_line_id=line.id,
                source_order_id=order.id,
                retained_order_id=order.id,
            )
        )
    if addon_lines:
        await session.flush()
    record_operation(
        session,
        company_id=tenant.company_id,
        actor_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
        action="gaming_pos_charge_voided",
        entity_type="GamingSession",
        entity_id=gaming_session.id,
        operation_id=idempotency_key,
        before={
            "session_status": payload.expected_session_status,
            "session_amount_minor": original_amount_minor,
            "source_order_status": payload.expected_order_status,
            "source_order_total_minor": original_total_minor,
            "gaming_charge_line_id": str(gaming_charge_line.id),
        },
        after=response.model_dump(mode="json"),
        reason=payload.reason,
    )
    await consume_checkout_claim(session, checkout_claim)
    await session.flush()
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


class RetainedMistakeReviewRead(BaseModel):
    order_id: UUID
    original_receipt_id: UUID
    gaming_session_id: UUID
    expected_checkout_version: int
    review_hash: str
    total_minor: int
    item_count: int


class RetainedMistakeCorrectionRequest(BaseModel):
    original_receipt_id: UUID
    expected_checkout_version: int = Field(ge=1)
    review_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    all_items_mistaken_not_supplied: bool = Field(strict=True)
    reason: str = Field(min_length=3, max_length=500)

    @field_validator("all_items_mistaken_not_supplied")
    @classmethod
    def require_explicit_attestation(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Confirm every retained item was mistaken and none were supplied")
        return value

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        clean = value.strip()
        if len(clean) < 3 or clean in _LEGACY_VOID_REASONS:
            raise ValueError(
                "Enter an explicit mistake-correction reason of at least 3 characters"
            )
        return clean


class RetainedMistakeCorrectionRead(BaseModel):
    correction_id: UUID
    order_id: UUID
    original_receipt_id: UUID
    gaming_session_id: UUID
    order_status: Literal["void"] = "void"


def _require_retained_correction_owner(tenant: TenantContext) -> None:
    if not has_owner_role(tenant.roles):
        raise ForbiddenError("Only an Owner can cancel mistaken retained Gaming items.")
    if tenant.branch_id is None or tenant.terminal_id is None:
        raise BusinessRuleError(
            "Select the exact branch and POS terminal holding this bill."
        )


async def _review_retained_mistake(
    session, order: Order, tenant: TenantContext, claim_token: str
):
    if order.status != "held" or order.type != "session" or order.table_id is not None:
        raise BusinessRuleError(
            "Only an unpaid held retained Gaming add-on bill can be corrected."
        )
    if any(
        getattr(order, field, None) is not None
        for field in (
            "invoice_no",
            "invoice_issued_at",
            "fiscal_year",
            "irn",
            "irn_ack_no",
            "irn_acknowledged_at",
            "e_invoice_qr",
            "closed_at",
            "source_integrity_revision",
        )
    ) or any(
        int(getattr(order, field, 0) or 0) != 0
        for field in (
            "tip_minor",
            "manual_discount_minor",
            "points_redeemed_minor",
        )
    ):
        raise BusinessRuleError(
            "This bill has settlement evidence and cannot use mistake correction."
        )
    for model in (Payment, Refund, MembershipBenefitReservation):
        if (
            await session.execute(
                select(model.id).where(model.order_id == order.id).limit(1)
            )
        ).scalar_one_or_none():
            raise BusinessRuleError(
                "This bill has payment, refund, or benefit evidence; correction is blocked."
            )
    if (
        await session.execute(
            select(StockMovement.id).where(StockMovement.ref_id == order.id).limit(1)
        )
    ).scalar_one_or_none():
        raise BusinessRuleError(
            "This bill has inventory movement evidence; correction requires reconciliation."
        )
    claim = await validate_checkout_claim(
        session,
        order=order,
        claimant_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
        paid_minor=0,
        token=claim_token,
    )
    shift = (
        await session.execute(
            select(Shift)
            .where(
                Shift.id == order.shift_id,
                Shift.company_id == tenant.company_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="correcting mistaken retained Gaming items",
    )
    receipt = (
        await session.execute(
            select(GamingVoidReceipt).where(
                GamingVoidReceipt.company_id == tenant.company_id,
                GamingVoidReceipt.retained_order_id == order.id,
            )
        )
    ).scalar_one_or_none()
    if (
        receipt is None
        or receipt.mode != "unlinked_addons"
        or receipt.retained_total_minor != order.total_minor
    ):
        raise BusinessRuleError(
            "Only the original unlinked retained add-on bill supports this correction."
        )
    source = (
        await session.execute(
            select(GamingSession)
            .where(
                GamingSession.id == receipt.gaming_session_id,
                GamingSession.company_id == tenant.company_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    station = (
        await session.get(Station, source.station_id) if source is not None else None
    )
    if (
        source is None
        or source.status != "cancelled"
        or source.order_id is not None
        or source.retained_addon_order_id != order.id
        or station is None
        or station.company_id != tenant.company_id
        or station.branch_id != tenant.branch_id
    ):
        raise BusinessRuleError(
            "Cancelled session and original retained bill evidence do not match."
        )
    # Lock the same lines protected by 0093; the deferred DB guard checks the exact bijection.
    lines = (
        (
            await session.execute(
                select(OrderLine)
                .where(OrderLine.order_id == order.id)
                .order_by(OrderLine.id)
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    if (
        not lines
        or len(lines) != receipt.addon_count
        or any(line.voided_at is not None for line in lines)
    ):
        raise BusinessRuleError(
            "Retained item evidence changed; nothing was cancelled."
        )
    require_exact_reviewed_order_aggregate(order=order, active_lines=list(lines))
    bill_snapshot, line_snapshot, review_hash = await retained_bill_snapshot(
        session, order.id
    )
    if any(
        bill_snapshot.get(field) is not None
        for field in (
            "invoice_no",
            "invoice_issued_at",
            "fiscal_year",
            "irn",
            "irn_ack_no",
            "irn_acknowledged_at",
            "e_invoice_qr",
            "closed_at",
            "source_integrity_revision",
        )
    ):
        raise BusinessRuleError(
            "This bill has settlement evidence and cannot use mistake correction."
        )
    return receipt, claim, bill_snapshot, line_snapshot, review_hash


@router.get(
    "/orders/{order_id}/retained-mistake-review",
    response_model=RetainedMistakeReviewRead,
)
async def review_retained_mistake(
    order_id: UUID,
    session: SessionDep,
    checkout_claim_token: Annotated[str, Header(alias="X-Checkout-Claim")],
    tenant: TenantContext = Depends(requires("gaming.write", "pos.void", "pos.write")),
) -> RetainedMistakeReviewRead:
    _require_retained_correction_owner(tenant)
    order = (
        await session.execute(
            select(Order)
            .where(Order.id == order_id, Order.company_id == tenant.company_id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="reviewing mistaken retained Gaming items",
    )
    receipt, _claim, _bill, lines, review_hash = await _review_retained_mistake(
        session, order, tenant, checkout_claim_token
    )
    return RetainedMistakeReviewRead(
        order_id=order.id,
        original_receipt_id=receipt.id,
        gaming_session_id=receipt.gaming_session_id,
        expected_checkout_version=order.checkout_version,
        review_hash=review_hash,
        total_minor=order.total_minor,
        item_count=len(lines),
    )


@router.post(
    "/orders/{order_id}/retained-mistake-correction",
    response_model=RetainedMistakeCorrectionRead,
)
async def correct_retained_mistake(
    order_id: UUID,
    payload: RetainedMistakeCorrectionRequest,
    session: SessionDep,
    request: Request,
    checkout_claim_token: Annotated[str, Header(alias="X-Checkout-Claim")],
    tenant: TenantContext = Depends(requires("gaming.write", "pos.void", "pos.write")),
) -> RetainedMistakeCorrectionRead:
    _require_retained_correction_owner(tenant)
    key, request_hash = _require_idempotency(request)
    reviewed_payload = payload.model_dump(mode="json")
    order = (
        await session.execute(
            select(Order).where(
                Order.id == order_id, Order.company_id == tenant.company_id
            )
        )
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="correcting mistaken retained Gaming items",
    )
    existing = (
        (
            await session.execute(
                select(GamingRetainedBillCorrection).where(
                    GamingRetainedBillCorrection.company_id == tenant.company_id,
                    or_(
                        GamingRetainedBillCorrection.retained_order_id == order.id,
                        GamingRetainedBillCorrection.idempotency_key == key,
                    ),
                )
            )
        )
        .scalars()
        .all()
    )
    if existing:
        correction = existing[0]
        if (
            len(existing) != 1
            or correction.retained_order_id != order.id
            or correction.idempotency_key != key
            or correction.request_hash != request_hash
            or correction.actor_user_id != tenant.user_id
            or correction.terminal_id != tenant.terminal_id
            or correction.request_payload != reviewed_payload
        ):
            raise IdempotencyConflict(
                "This retained bill already has a different immutable correction."
            )
        return RetainedMistakeCorrectionRead.model_validate(correction.response_payload)
    replay = await check_or_reserve(
        session,
        key=key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return RetainedMistakeCorrectionRead.model_validate(replay["body"])
    # Reserve the global idempotency key before the Order lock, matching settlement.
    order = (
        await session.execute(
            select(Order)
            .where(Order.id == order_id, Order.company_id == tenant.company_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalar_one()
    if (
        await session.execute(
            select(GamingRetainedBillCorrection.id).where(
                GamingRetainedBillCorrection.retained_order_id == order.id,
            )
        )
    ).scalar_one_or_none() is not None:
        raise IdempotencyConflict(
            "This retained bill already has an immutable correction."
        )
    receipt, claim, bill, lines, review_hash = await _review_retained_mistake(
        session, order, tenant, checkout_claim_token
    )
    if (
        receipt.id != payload.original_receipt_id
        or int(order.checkout_version) != payload.expected_checkout_version
        or review_hash != payload.review_hash
    ):
        raise ConflictError(
            "This retained bill changed after review. Reload it; nothing was cancelled."
        )
    now = datetime.now(UTC)
    response = RetainedMistakeCorrectionRead(
        correction_id=uuid4(),
        order_id=order.id,
        original_receipt_id=receipt.id,
        gaming_session_id=receipt.gaming_session_id,
    )
    session.add(
        GamingRetainedBillCorrection(
            id=response.correction_id,
            company_id=tenant.company_id,
            original_receipt_id=receipt.id,
            retained_order_id=order.id,
            gaming_session_id=receipt.gaming_session_id,
            actor_user_id=tenant.user_id,
            terminal_id=tenant.terminal_id,
            expected_checkout_version=payload.expected_checkout_version,
            all_items_mistaken_not_supplied=True,
            reason=payload.reason,
            idempotency_key=key,
            request_hash=request_hash,
            review_hash=review_hash,
            order_snapshot=bill,
            line_snapshot=lines,
            request_payload=reviewed_payload,
            response_payload=response.model_dump(mode="json"),
            corrected_at=now,
        )
    )
    order.status = "void"
    await consume_checkout_claim(session, claim)
    await session.flush()
    session.add(
        AuditLog(
            actor_user_id=tenant.user_id,
            company_id=tenant.company_id,
            action="gaming_retained_bill_mistake_correction",
            entity_type="Order",
            entity_id=str(order.id),
            terminal_id=tenant.terminal_id,
            reason=payload.reason,
            operation_id=key,
            source_reference=str(order.id),
            created_at=now,
            before={"status": "held", "original_receipt_id": str(receipt.id)},
            after={
                **response.model_dump(mode="json"),
                "all_items_mistaken_not_supplied": True,
                "review_hash": review_hash,
                "no_money_collected_or_refunded": True,
            },
        )
    )
    await store_response(
        session,
        key=key,
        status_code=status.HTTP_200_OK,
        body=response.model_dump(mode="json"),
    )
    return response


@router.delete("/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
async def void_held_order(
    order_id: UUID,
    payload: VoidOrderRequest,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.void")),
    checkout_claim_token: Annotated[
        str | None,
        Header(alias="X-Checkout-Claim"),
    ] = None,
) -> None:
    """Clear a held order that shouldn't be billed (mistake, duplicate,
    customer walked out). Only the shift's opener or a protected owner may
    do this — same accountability rule as billing it.
    """
    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="voiding an order",
    )
    await _reject_generic_gaming_bill_void(session, order_id=order.id)
    if order.status == "void":
        # A lost response followed by the same command is harmless, but a new
        # reason is not the same business action. Compare against the latest
        # cancellation batch: whole-order void stamps every then-active line
        # with one timestamp/reason while preserving older line cancellations.
        latest_void_at = (
            await session.execute(
                select(func.max(OrderLine.voided_at)).where(
                    OrderLine.order_id == order.id,
                    OrderLine.voided_at.is_not(None),
                )
            )
        ).scalar_one_or_none()
        latest_reasons: set[str | None] = set()
        if latest_void_at is not None:
            latest_reasons = set(
                (
                    await session.execute(
                        select(OrderLine.void_reason)
                        .where(
                            OrderLine.order_id == order.id,
                            OrderLine.voided_at == latest_void_at,
                        )
                        .distinct()
                    )
                )
                .scalars()
                .all()
            )
        if latest_reasons == {payload.reason}:
            return None
        recorded = next(iter(latest_reasons), None)
        detail = (
            f' The recorded reason is "{recorded}".'
            if len(latest_reasons) == 1 and recorded
            else " Its original reason cannot be changed or safely reconstructed."
        )
        raise BusinessRuleError(
            "This order was already voided with a different reason."
            f"{detail} Reload order history before taking another action."
        )
    if order.status not in ("open", "held"):
        raise BusinessRuleError(f"cannot clear an order in status={order.status}")
    paid_minor = await _paid_total(session, order.id)
    checkout_claim = await authorize_checkout_claim_for_void(
        session,
        order=order,
        claimant_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
        paid_minor=paid_minor,
        token=checkout_claim_token,
    )
    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="clearing a held order",
    )
    require_shift_opener(
        shift,
        user_id=tenant.user_id,
        protected_access=tenant.protected_access,
        operation="clear an order on this shift",
    )
    active_lines = (
        (
            await session.execute(
                select(OrderLine)
                .where(
                    OrderLine.order_id == order.id,
                    OrderLine.voided_at.is_(None),
                )
                .order_by(OrderLine.id)
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    if any(
        line.kitchen_released_at is not None and (line.kitchen_status or "queued") == "served"
        for line in active_lines
    ):
        raise BusinessRuleError(
            "At least one kitchen item was already served. Finish the bill and use "
            "the protected refund workflow instead of voiding its service history."
        )
    now = datetime.now(timezone.utc)
    for line in active_lines:
        line.voided_at = now
        line.voided_by = tenant.user_id
        line.void_reason = payload.reason
        line.kitchen_void_acknowledged_at = None
        line.kitchen_void_acknowledged_by = None
    order.status = "void"
    order.notes = f"{order.notes + ' — ' if order.notes else ''}Voided: {payload.reason}"[:500]
    await _release_table_if_no_active_orders(session, order)
    # The lease and the order transition are one transaction. A concurrent
    # payment and void serialize on the order row, so exactly one can win.
    await consume_checkout_claim(session, checkout_claim)
    await session.flush()


@router.get("/orders/{order_id}", response_model=OrderRead)
async def get_order(
    order_id: UUID,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.read")),
) -> OrderRead:
    order = await session.get(Order, order_id)
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="viewing an order",
    )
    _require_order_read_visibility(order, tenant)
    return await _build_order_read(session, order)


class OrderListItem(BaseModel):
    """Slim row for the order-history list."""

    corrected_minor: int = 0
    receipt_correction: ReceiptCorrectionRead | None = None

    id: UUID
    invoice_no: str | None
    type: str
    status: str
    table_id: UUID | None = None
    source_label: str | None = None
    total_minor: int
    items_count: int
    customer_name: str | None
    created_at: datetime
    held_at: datetime | None = None
    # Checkout claims snapshot this database-maintained version. Shared POS
    # clients must compare the list row against the claim they just acquired;
    # omitting it makes every version-bumped Tables/Gaming bill look stale.
    checkout_version: int
    # What was actually collected, and what's still left to give back after
    # every refund already issued — the Refunds screen is the only consumer
    # of these two, added so it has something real to net against instead of
    # trusting a raw gross figure across repeat partial refunds.
    paid_minor: int = 0
    refundable_minor: int = 0
    pending_refund_minor: int = 0
    # Exact distinct rails actually collected for this order. The server still
    # resolves and validates `mode=original` when accepting a refund; this
    # summary exists so clients can label that action truthfully and hide it
    # for mixed-payment history instead of guessing.
    payment_methods: list[PosPaymentMethod] = Field(default_factory=list)


class HeldOrderPageCursor(BaseModel):
    held_at: AwareDatetime
    created_at: AwareDatetime
    order_id: UUID
    company_id: UUID
    branch_id: UUID
    terminal_id: UUID
    table_id: UUID | None

    def encode(self) -> str:
        return base64.urlsafe_b64encode(self.model_dump_json().encode()).decode("ascii").rstrip("=")

    @classmethod
    def decode(cls, token: str, tenant: TenantContext, table_id: UUID | None) -> HeldOrderPageCursor:
        try:
            data = base64.b64decode(token + "=" * (-len(token) % 4), altchars=b"-_", validate=True)
            cursor = cls.model_validate_json(data)
        except (ValueError, binascii.Error) as error:
            raise BusinessRuleError("Invalid held-bill cursor. Refresh Bills to start again.") from error
        if (cursor.company_id, cursor.branch_id, cursor.terminal_id, cursor.table_id) != (
            tenant.company_id, tenant.branch_id, tenant.terminal_id, table_id
        ):
            raise BusinessRuleError("This held-bill cursor belongs to a different queue. Refresh Bills.")
        return cursor


@router.get("/orders", response_model=list[OrderListItem])
async def list_orders(
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.read")),
    from_date: date | None = None,
    to_date: date | None = None,
    status_filter: list[str] | None = Query(default=None, alias="status"),
    table_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1)] = 200,
    held_cursor: Annotated[str | None, Query(max_length=1024)] = None,
    response: Response = None,
) -> list[OrderListItem]:
    """List orders, newest first.

    Defaults to today if no date filter given. When `status` is passed
    (e.g. the POS held-orders queue), the date window is skipped entirely —
    a held order shouldn't vanish from the queue just because it crossed
    local midnight.
    """
    if tenant.branch_id is None:
        raise BusinessRuleError(
            "This account has no branch assigned. Assign one before viewing orders."
        )
    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required before viewing orders.")
    stmt = select(Order).where(
        Order.company_id == tenant.company_id,
        Order.branch_id == tenant.branch_id,
        Order.terminal_id == tenant.terminal_id,
    )
    if not tenant.protected_access:
        # A direct draft is private until its owner atomically publishes and
        # claims it. Table/session work remains collaborative, and protected
        # owners retain visibility for the explicit orphan-recovery workflow.
        stmt = stmt.where(
            or_(
                Order.status != "open",
                Order.table_id.is_not(None),
                Order.type == "session",
                Order.opened_by == tenant.user_id,
            )
        )
    if status_filter:
        stmt = stmt.where(Order.status.in_(status_filter))
    else:
        timezone_name = await company_timezone(session, tenant.company_id)
        today = local_today(timezone_name)
        f_d = from_date or today
        t_d = to_date or today
        f_dt, t_dt = local_date_bounds_utc(f_d, t_d, timezone_name)
        stmt = stmt.where(Order.created_at >= f_dt, Order.created_at < t_dt)
    if table_id is not None:
        stmt = stmt.where(Order.table_id == table_id)
    held_queue = bool(status_filter) and set(status_filter) == {"held"}
    page_size = min(limit, 500)
    if held_queue:
        held_time = func.coalesce(Order.held_at, Order.created_at)
        if held_cursor is not None:
            cursor = HeldOrderPageCursor.decode(held_cursor, tenant, table_id)
            stmt = stmt.where(
                tuple_(held_time, Order.created_at, Order.id)
                > tuple_(cursor.held_at, cursor.created_at, cursor.order_id)
            )
        stmt = stmt.order_by(held_time, Order.created_at, Order.id).limit(page_size + 1)
    else:
        if held_cursor is not None:
            raise BusinessRuleError("A held-bill cursor requires the held status filter.")
        stmt = stmt.order_by(Order.created_at.desc()).limit(page_size)

    rows = (await session.execute(stmt)).scalars().all()
    if held_queue:
        if response is not None:
            response.headers["X-Held-Orders-Page"] = "1"
            if len(rows) > page_size:
                last = rows[page_size - 1]
                response.headers["X-Next-Held-Order-Cursor"] = HeldOrderPageCursor(
                    held_at=last.held_at or last.created_at, created_at=last.created_at,
                    order_id=last.id, company_id=tenant.company_id, branch_id=tenant.branch_id,
                    terminal_id=tenant.terminal_id, table_id=table_id,
                ).encode()
        rows = rows[:page_size]
    if not rows:
        return []

    order_ids = [o.id for o in rows]
    counts_by_order = dict(
        (
            await session.execute(
                select(OrderLine.order_id, func.count())
                .where(
                    OrderLine.order_id.in_(order_ids),
                    OrderLine.voided_at.is_(None),
                )
                .group_by(OrderLine.order_id)
            )
        ).all()
    )
    table_ids = [o.table_id for o in rows if o.table_id is not None]
    codes_by_table = (
        dict(
            (
                await session.execute(select(Table.id, Table.code).where(Table.id.in_(table_ids)))
            ).all()
        )
        if table_ids
        else {}
    )
    station_by_order = dict(
        (
            await session.execute(
                select(GamingSession.order_id, Station.name)
                .join(Station, Station.id == GamingSession.station_id)
                .where(GamingSession.order_id.in_(order_ids))
            )
        ).all()
    )
    payment_rows = (
        await session.execute(
            select(
                Payment.order_id,
                effective_payment_method(),
                func.coalesce(func.sum(Payment.amount_minor), 0),
            )
            .where(Payment.order_id.in_(order_ids))
            .group_by(Payment.order_id, effective_payment_method())
        )
    ).all()
    paid_by_order: dict[UUID, int] = {}
    methods_by_order: dict[UUID, set[str]] = {}
    for order_id, method, amount in payment_rows:
        paid_by_order[order_id] = paid_by_order.get(order_id, 0) + int(amount or 0)
        methods_by_order.setdefault(order_id, set()).add(str(method))
    refunded_by_order = dict(
        (
            await session.execute(
                select(Refund.order_id, func.coalesce(func.sum(Refund.amount_minor), 0))
                .where(Refund.order_id.in_(order_ids))
                .group_by(Refund.order_id)
            )
        ).all()
    )
    reserved_by_order = dict(
        (
            await session.execute(
                select(
                    PosRefundRequest.order_id,
                    func.coalesce(func.sum(PosRefundRequest.amount_minor), 0),
                )
                .outerjoin(Refund, Refund.request_id == PosRefundRequest.id)
                .outerjoin(
                    PosRefundWithdrawal,
                    PosRefundWithdrawal.refund_request_id == PosRefundRequest.id,
                )
                .where(
                    PosRefundRequest.order_id.in_(order_ids),
                    Refund.id.is_(None),
                    PosRefundWithdrawal.id.is_(None),
                )
                .group_by(PosRefundRequest.order_id)
            )
        ).all()
    )

    out: list[OrderListItem] = []
    receipt_corrections = await corrections_for_orders(
        session, company_id=tenant.company_id, order_ids=[o.id for o in rows],
    )
    for o in rows:
        if o.table_id is not None and o.table_id in codes_by_table:
            label = f"Table {codes_by_table[o.table_id]}"
        else:
            label = station_by_order.get(o.id)
        paid = int(paid_by_order.get(o.id, 0))
        refunded = int(refunded_by_order.get(o.id, 0))
        reserved = int(reserved_by_order.get(o.id, 0))
        no_value = receipt_corrections.get(o.id)
        corrected_minor = no_value.amount_minor if no_value else 0
        out.append(
            OrderListItem(
                corrected_minor=corrected_minor,
                receipt_correction=correction_metadata(no_value) if no_value else None,
                id=o.id,
                invoice_no=o.invoice_no,
                type=o.type,
                status=o.status,
                table_id=o.table_id,
                source_label=label,
                total_minor=o.total_minor,
                items_count=int(counts_by_order.get(o.id, 0)),
                customer_name=o.customer_name,
                created_at=o.created_at,
                held_at=o.held_at,
                checkout_version=int(o.checkout_version),
                paid_minor=paid,
                refundable_minor=max(0, paid - refunded - reserved - corrected_minor),
                pending_refund_minor=reserved,
                payment_methods=[
                    method
                    for method in _POS_PAYMENT_METHOD_ORDER
                    if method in methods_by_order.get(o.id, set())
                ],
            )
        )
    return out


class ShiftRead(BaseModel):
    receipt_corrections_minor: int = 0
    receipt_corrections: list[ReceiptCorrectionRead] = Field(default_factory=list)
    # Current linked-receipt view; original closure fields below remain history.
    # UPI is tender-aware receipt value, not bank balance or refund payout value.
    effective_net_collections_minor: int = 0
    effective_upi_collections_minor: int = 0
    tender_correction_minor: int = 0
    reconstructed_cash_collections_minor: int | None = None
    reconstructed_upi_collections_minor: int | None = None
    reconstructed_expected_minor: int | None = None
    collection_basis: str = "original_recorded_shift"
    id: UUID
    branch_id: UUID
    terminal_id: UUID | None = None
    status: str
    opened_at: datetime
    closed_at: datetime | None
    opening_float_minor: int
    expected_minor: int | None
    counted_minor: int | None
    variance_minor: int | None
    # Sum of Payment.amount_minor across ALL methods for this shift — unlike
    # expected_minor (cash-drawer float, cash payments only, used for till
    # reconciliation), this is the actual total sold through the POS. Naturally
    # resets to 0 for the next shift since it's scoped by shift_id, not a
    # running total.
    pos_sales_minor: int
    # Paid membership terms collected on this exact shift. Kept separate from
    # POS item sales while still contributing to the operational shift total.
    membership_sales_minor: int
    # Accurate name for Payment receipts + membership receipts. Payment rows
    # may include tips and this is before refunds, so this is not net sales.
    gross_collections_minor: int
    # Gross receipts by payment rail across POS and membership collections.
    # These remain separate from ``expected_minor``: only cash affects the
    # physical drawer, while card/UPI/other receipts still belong in the
    # shift's commercial reconciliation.
    cash_collections_minor: int
    card_collections_minor: int
    upi_collections_minor: int
    other_collections_minor: int
    settled_pos_refunds_minor: int
    settled_membership_refunds_minor: int
    total_refunds_minor: int
    net_collections_minor: int
    # Backward-compatible alias for older clients. New UI must label it gross
    # collections, never net sales.
    total_sales_minor: int
    opened_by: UUID
    opened_by_name: str | None = None
    opened_by_email: str | None = None
    # Backward-compatible receipt fact. It is not a protocol-vintage marker:
    # ordinary web opens are intentionally unkeyed.
    opening_receipt_recorded: bool = False
    # NULL identifies a shift migrated from before 0069 (or a pre-0069
    # server). Every opening created after 0069 reports revision 1, including
    # unkeyed web openings, so native recovery never mistakes them for legacy.
    opening_protocol_revision: int | None = None
    # Safe client-class fact only; the causal opening key is never exposed.
    # Web uses this to explain why an Android-origin shift must normally be
    # closed from its retained tablet lifecycle.
    opening_client_platform: Literal["web", "android", "ios"] | None = None
    # Random app-install discriminator used by Android's retained causal-close
    # proof. It is echoed only when this request already presents the exact
    # Android installation UUID; browsers and other installations receive
    # NULL. Native clients use it for a fail-closed offline ownership check.
    opening_client_installation_id: UUID | None = None
    # NULL on open shifts and on historical shifts closed before migration
    # 0066. New closes preserve the first authenticated closer permanently.
    closed_by: UUID | None = None
    closed_by_name: str | None = None
    closed_by_email: str | None = None


async def _shift_feedback_error(
    session,
    shift: Shift,
    *,
    issue: str,
    message: str,
    next_action: str,
    blocker_count: int | None = None,
    known_branch: Branch | None = None,
    known_terminal: Terminal | None = None,
) -> BusinessRuleError:
    """Build a staff-readable shift error without weakening tenant scope.

    Callers validate the shift against the authenticated company, branch, and
    workspace before using this helper. Names are returned only from rows that
    match that validated scope, so a guessed UUID cannot disclose another
    tenant's staff or workspace details.

    The prose remains complete for older clients that show only
    ``error.message``. Structured details let current clients present the same
    facts cleanly without parsing the message.
    """
    opener = await session.get(User, shift.opened_by)
    if opener is None or opener.company_id != shift.company_id:
        opener_name = "Unknown staff member"
    else:
        opener_name = opener.name.strip() or "Unknown staff member"

    branch = known_branch or await session.get(Branch, shift.branch_id)
    if branch is None or branch.company_id != shift.company_id:
        branch_name = "this shop"
    else:
        branch_name = branch.name.strip() or "this shop"

    terminal = known_terminal or await session.get(Terminal, shift.terminal_id)
    if terminal is None or terminal.branch_id != shift.branch_id:
        workspace_name = "the current workspace"
    else:
        workspace_name = terminal.name.strip() or "the current workspace"

    opened_at = shift.opened_at
    if opened_at.tzinfo is None:
        opened_at = opened_at.replace(tzinfo=UTC)
    opened_at_utc = opened_at.astimezone(UTC)
    opened_at_display = opened_at_utc.strftime("%d %b %Y at %H:%M UTC")

    details: dict[str, object] = {
        "issue": issue,
        "shift_id": str(shift.id),
        "shift_status": shift.status,
        "opened_by_name": opener_name,
        "opened_at": opened_at_utc.isoformat(),
        "opened_at_display": opened_at_display,
        "branch_name": branch_name,
        "workspace_name": workspace_name,
        "next_action": next_action,
    }
    if blocker_count is not None:
        details["blocker_count"] = blocker_count

    return BusinessRuleError(
        f"{message} Shift opened by {opener_name} on {opened_at_display} in "
        f"{workspace_name}. {next_action}",
        details=details,
    )


@router.get("/shifts", response_model=list[ShiftRead])
async def list_shifts(
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.read")),
    only_open: bool = False,
    limit: int = 50,
    shift_id: UUID | None = None,
) -> list[ShiftRead]:
    """Return till reconciliation and collection totals without conflating them.

    ``expected_minor`` remains the physical cash-drawer expectation maintained
    by the payment/refund write paths.  Collection totals are instead derived
    from immutable payment and *settlement* facts for this exact shift.  In
    particular, accepted or in-progress refund requests are reservations, not
    money that has left the business, so they must never reduce net
    collections here.
    """
    sales_subq = (
        select(func.coalesce(func.sum(Payment.amount_minor), 0))
        .where(Payment.shift_id == Shift.id)
        .correlate(Shift)
        .scalar_subquery()
    )
    membership_sales_subq = (
        select(func.coalesce(func.sum(MembershipPayment.amount_minor), 0))
        .where(MembershipPayment.shift_id == Shift.id)
        .correlate(Shift)
        .scalar_subquery()
    )

    def payment_rail_total(method: str):
        pos_total = (
            select(func.coalesce(func.sum(Payment.amount_minor), 0))
            .where(Payment.shift_id == Shift.id, Payment.method == method)
            .correlate(Shift)
            .scalar_subquery()
        )
        membership_total = (
            select(func.coalesce(func.sum(MembershipPayment.amount_minor), 0))
            .where(
                MembershipPayment.shift_id == Shift.id,
                MembershipPayment.method == method,
            )
            .correlate(Shift)
            .scalar_subquery()
        )
        return pos_total + membership_total

    cash_collections_subq = payment_rail_total("cash")
    card_collections_subq = payment_rail_total("card")
    upi_collections_subq = payment_rail_total("upi")
    membership_refunds_subq = (
        select(func.coalesce(func.sum(MembershipRefundSettlement.amount_minor), 0))
        .where(MembershipRefundSettlement.shift_id == Shift.id)
        .correlate(Shift)
        .scalar_subquery()
    )
    pos_refunds_subq = (
        select(func.coalesce(func.sum(Refund.amount_minor), 0))
        .where(Refund.settlement_shift_id == Shift.id)
        .correlate(Shift)
        .scalar_subquery()
    )
    opener_user = aliased(User, name="shift_opener")
    closer_user = aliased(User, name="shift_closer")
    stmt = (
        select(
            Shift,
            opener_user.name,
            opener_user.email,
            closer_user.name,
            closer_user.email,
            sales_subq.label("pos_sales"),
            membership_sales_subq.label("membership_sales"),
            cash_collections_subq.label("cash_collections"),
            card_collections_subq.label("card_collections"),
            upi_collections_subq.label("upi_collections"),
            pos_refunds_subq.label("pos_refunds"),
            membership_refunds_subq.label("membership_refunds"),
        )
        .outerjoin(opener_user, opener_user.id == Shift.opened_by)
        .outerjoin(closer_user, closer_user.id == Shift.closed_by)
        .where(Shift.company_id == tenant.company_id)
        .order_by(Shift.opened_at.desc())
        .limit(min(limit, 200))
    )
    if tenant.branch_id is not None:
        stmt = stmt.where(Shift.branch_id == tenant.branch_id)
    if tenant.terminal_id is not None:
        stmt = stmt.where(Shift.terminal_id == tenant.terminal_id)
    if shift_id is not None:
        stmt = stmt.where(Shift.id == shift_id)
    if only_open:
        stmt = stmt.where(Shift.status == "open")
    rows = (await session.execute(stmt)).all()
    from app.models import PosReceiptCorrection

    no_value_by_shift: dict[UUID, list] = {}
    if rows:
        no_value_rows = await session.scalars(select(PosReceiptCorrection).where(
            PosReceiptCorrection.company_id == tenant.company_id,
            PosReceiptCorrection.original_shift_id.in_([row[0].id for row in rows]),
        ))
        for correction in no_value_rows:
            no_value_by_shift.setdefault(correction.original_shift_id, []).append(correction)
    correction_totals = dict((await session.execute(select(PaymentTenderCorrection.shift_id,
        func.sum(PaymentTenderCorrection.amount_minor)).where(PaymentTenderCorrection.company_id == tenant.company_id,
        PaymentTenderCorrection.shift_id.in_([row[0].id for row in rows])).group_by(PaymentTenderCorrection.shift_id))).all()) if rows else {}
    result = []
    for (
        s,
        opener_name,
        opener_email,
        closer_name,
        closer_email,
        pos_sales_value,
        membership_sales_value,
        cash_collections_value,
        card_collections_value,
        upi_collections_value,
        pos_refunds_value,
        membership_refunds_value,
    ) in rows:
        pos_sales = int(pos_sales_value or 0)
        membership_sales = int(membership_sales_value or 0)
        gross_collections = pos_sales + membership_sales
        cash_collections = int(cash_collections_value or 0)
        card_collections = int(card_collections_value or 0)
        upi_collections = int(upi_collections_value or 0)
        other_collections = (
            gross_collections - cash_collections - card_collections - upi_collections
        )
        pos_refunds = int(pos_refunds_value or 0)
        membership_refunds = int(membership_refunds_value or 0)
        total_refunds = pos_refunds + membership_refunds
        no_value_minor = sum(row.amount_minor for row in no_value_by_shift.get(s.id, []))
        reconstructed_upi = upi_collections + int(correction_totals.get(s.id, 0))
        result.append(
            ShiftRead(
                receipt_corrections_minor=no_value_minor,
                effective_net_collections_minor=gross_collections - total_refunds - no_value_minor,
                effective_upi_collections_minor=reconstructed_upi - no_value_minor,
                receipt_corrections=[
                    correction_metadata(row) for row in no_value_by_shift.get(s.id, [])
                ],
                id=s.id,
                tender_correction_minor=int(correction_totals.get(s.id, 0)),
                reconstructed_cash_collections_minor=cash_collections-int(correction_totals.get(s.id, 0)),
                reconstructed_upi_collections_minor=reconstructed_upi,
                reconstructed_expected_minor=(int(s.expected_minor)-int(correction_totals.get(s.id, 0))) if s.expected_minor is not None else None,
                branch_id=s.branch_id,
                terminal_id=s.terminal_id,
                status=s.status,
                opened_at=s.opened_at,
                closed_at=s.closed_at,
                opening_float_minor=int(s.opening_float_minor or 0),
                expected_minor=int(s.expected_minor) if s.expected_minor is not None else None,
                counted_minor=int(s.counted_minor) if s.counted_minor is not None else None,
                variance_minor=int(s.variance_minor) if s.variance_minor is not None else None,
                pos_sales_minor=pos_sales,
                membership_sales_minor=membership_sales,
                gross_collections_minor=gross_collections,
                cash_collections_minor=cash_collections,
                card_collections_minor=card_collections,
                upi_collections_minor=upi_collections,
                other_collections_minor=other_collections,
                settled_pos_refunds_minor=pos_refunds,
                settled_membership_refunds_minor=membership_refunds,
                total_refunds_minor=total_refunds,
                net_collections_minor=gross_collections - total_refunds,
                total_sales_minor=gross_collections,
                opened_by=s.opened_by,
                opened_by_name=opener_name,
                opened_by_email=opener_email,
                opening_receipt_recorded=s.opening_action_id is not None,
                opening_protocol_revision=s.opening_protocol_revision,
                opening_client_platform=s.opening_client_platform,
                opening_client_installation_id=_shift_read_installation_id(s, request),
                closed_by=s.closed_by,
                closed_by_name=closer_name,
                closed_by_email=closer_email,
            )
        )
    return result


@router.get(
    "/shifts/recovery-candidates",
    response_model=list[ShiftRecoveryCandidateRead],
)
async def list_android_shift_recovery_candidates(
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.shift.close")),
) -> list[ShiftRecoveryCandidateRead]:
    """List only same-branch Android shifts for the protected recovery flow.

    Ordinary shift history remains terminal-scoped. This separate surface is
    available only to the protected audit owner because it reveals open shifts
    from other terminals and is intended solely to select a last-resort
    recovery target.
    """

    if not tenant.audit_access:
        raise ForbiddenError(
            "Only the protected audit owner can review Android shift recovery candidates."
        )
    if tenant.branch_id is None:
        raise BusinessRuleError(
            "This account has no branch assigned. Assign one before recovering a shift."
        )

    opener = aliased(User, name="recovery_shift_opener")
    rows = (
        await session.execute(
            select(Shift, Terminal, opener.name)
            .join(
                Terminal,
                (Terminal.id == Shift.terminal_id) & (Terminal.branch_id == Shift.branch_id),
            )
            .outerjoin(
                opener,
                (opener.id == Shift.opened_by) & (opener.company_id == Shift.company_id),
            )
            .where(
                Shift.company_id == tenant.company_id,
                Shift.branch_id == tenant.branch_id,
                Shift.status == "open",
                Shift.opening_protocol_revision == _SHIFT_OPENING_PROTOCOL_REVISION,
                Shift.opening_client_platform == "android",
            )
            .order_by(Shift.opened_at, Shift.id)
            .limit(200)
        )
    ).all()
    return [
        ShiftRecoveryCandidateRead(
            id=shift.id,
            branch_id=shift.branch_id,
            terminal_id=shift.terminal_id,
            terminal_name=terminal.name,
            terminal_device_id=terminal.device_id,
            terminal_is_active=terminal.is_active,
            opened_at=shift.opened_at,
            opened_by=shift.opened_by,
            opened_by_name=opened_by_name,
            opening_float_minor=int(shift.opening_float_minor or 0),
            expected_minor=int(shift.expected_minor or 0),
            opening_protocol_revision=int(shift.opening_protocol_revision),
            opening_client_platform="android",
            opening_client_installation_recorded=(
                shift.opening_client_installation_id is not None
            ),
        )
        for shift, terminal, opened_by_name in rows
    ]


def _zero_total_finalization_response(order: Order) -> dict:
    return {
        "order_id": str(order.id),
        "amount_minor": 0,
        "order_status": order.status,
        "invoice_no": order.invoice_no,
        "fiscal_year": order.fiscal_year,
        "invoice_issued_at": order.invoice_issued_at.isoformat()
        if order.invoice_issued_at
        else None,
    }


@router.post("/orders/{order_id}/finalize-zero", status_code=status.HTTP_200_OK)
async def finalize_zero_total_order(
    order_id: UUID,
    session: SessionDep,
    request: Request,
    background_tasks: BackgroundTasks,
    tenant: TenantContext = Depends(requires("pos.write")),
    checkout_claim_token: Annotated[
        str | None,
        Header(alias="X-Checkout-Claim"),
    ] = None,
) -> dict:
    """Settle an exact-zero bill without inventing a zero-value payment.

    This is primarily for a PS5/Shisha bill fully covered by a reserved member
    allowance. It remains an authenticated ``pos.write`` action with an
    exclusive checkout claim and mandatory Idempotency-Key.
    """
    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required for POS writes")
    if tenant.branch_id is None:
        raise BusinessRuleError("token has no branch_id")
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return existing_response["body"]

    loyalty_program = await load_loyalty_program(
        session, company_id=tenant.company_id, company_lock="share"
    )

    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="finalizing a zero-total order",
    )
    _require_private_direct_draft_creator(
        order,
        tenant,
        operation="finalized",
    )
    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    if order.status == "paid":
        # A new idempotency key is still a harmless read of the already-issued
        # zero invoice. The original key is normally replayed above.
        shift = require_operational_shift_scope(
            shift,
            company_id=tenant.company_id,
            branch_id=tenant.branch_id,
            terminal_id=tenant.terminal_id,
            operation="reviewing a finalized zero-total order",
        )
    else:
        shift = require_open_operational_shift(
            shift,
            company_id=tenant.company_id,
            branch_id=tenant.branch_id,
            terminal_id=tenant.terminal_id,
            operation="finalizing a zero-total order",
        )
    if order.branch_id != shift.branch_id or order.terminal_id != shift.terminal_id:
        raise BusinessRuleError("Order branch or terminal does not match its shift.")

    paid_total = await _paid_total(session, order.id)
    if int(order.total_minor or 0) != 0 or paid_total != 0:
        raise BusinessRuleError(
            "Only an unpaid order with an exact zero balance can use zero-total finalization."
        )
    checkout_claim = await validate_checkout_claim(
        session,
        order=order,
        claimant_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
        paid_minor=paid_total,
        token=checkout_claim_token,
    )
    if order.status == "paid":
        if not order.invoice_no or not order.invoice_issued_at:
            raise BusinessRuleError(
                "Paid zero-total order is missing its invoice; "
                "ask a protected owner to reconcile it."
            )
    else:
        if order.status not in ("open", "held"):
            raise BusinessRuleError(f"cannot finalize an order in status={order.status}")
        now = datetime.now(timezone.utc)
        await _finalize_order(
            session,
            order=order,
            company_id=tenant.company_id,
            actor_user_id=tenant.user_id,
            at=now,
            payment_method="zero_total",
            payment_breakdown_minor=_empty_pos_payment_breakdown(),
            loyalty_program=loyalty_program,
        )

    response = _zero_total_finalization_response(order)
    # The claim and the membership-covered invoice are consumed in one
    # transaction. A later flush/commit failure rolls both operations back.
    await consume_checkout_claim(session, checkout_claim)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=response,
    )
    return response


@router.post(
    "/orders/{order_id}/payments",
    response_model=PaymentRead,
    status_code=status.HTTP_201_CREATED,
)
async def record_payment(
    order_id: UUID,
    payload: PaymentCreate,
    session: SessionDep,
    request: Request,
    background_tasks: BackgroundTasks,
    tenant: TenantContext = Depends(requires("pos.write")),
    checkout_claim_token: Annotated[
        str | None,
        Header(alias="X-Checkout-Claim"),
    ] = None,
) -> PaymentRead:
    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required for POS writes")
    if tenant.branch_id is None:
        raise BusinessRuleError("token has no branch_id")
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return await _payment_read_from_stored_response(
            session,
            body=existing_response["body"],
            order_id=order_id,
        )

    loyalty_program = await load_loyalty_program(
        session, company_id=tenant.company_id, company_lock="share"
    )

    order = (
        await session.execute(
            select(Order)
            .where(
                Order.id == order_id,
                Order.company_id == tenant.company_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="recording a payment",
    )
    _require_private_direct_draft_creator(
        order,
        tenant,
        operation="paid",
    )
    if order.status in {"paid", "void", "refunded"}:
        raise BusinessRuleError(f"cannot pay an order in status={order.status}")
    shift = (
        await session.execute(
            select(Shift)
            .where(
                Shift.id == order.shift_id,
                Shift.company_id == tenant.company_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="recording a payment",
    )
    if order.branch_id != shift.branch_id or order.terminal_id != shift.terminal_id:
        raise BusinessRuleError("Order branch or terminal does not match its shift.")

    already_paid = await _paid_total(session, order_id)
    due_minor = max(0, int(order.total_minor or 0) - already_paid)
    checkout_claim = await validate_checkout_claim(
        session,
        order=order,
        claimant_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
        paid_minor=already_paid,
        token=checkout_claim_token,
    )
    _validate_confirmed_payment_balance(
        payload,
        order_total_minor=int(order.total_minor or 0),
        due_minor=due_minor,
    )
    if due_minor <= 0:
        raise BusinessRuleError(
            "Order balance is zero. Finalize it with the zero-total settlement action; "
            "do not record a payment."
        )
    if payload.amount_minor > due_minor:
        raise BusinessRuleError("payment exceeds amount due")

    # Tip is additional money collected alongside this payment — never part
    # of the amount-due match above (that protects the bill itself from
    # stale reads/split payments). It is folded in only from here on, into
    # what is actually recorded as collected/banked, so order.total_minor
    # ends up including it exactly like ledger.py and the reports balance
    # check (app/api/v1/reports/router.py) already expect.
    tip_minor = int(payload.tip_minor or 0)
    collected_minor = payload.amount_minor + tip_minor
    now = datetime.now(timezone.utc)
    if tip_minor:
        order.tip_minor = int(order.tip_minor or 0) + tip_minor
        order.total_minor = int(order.total_minor or 0) + tip_minor
    finalized = already_paid + collected_minor >= order.total_minor
    payment_breakdown_minor = None
    if finalized:
        payment_breakdown_minor = await _final_payment_breakdown(
            session,
            order_id=order_id,
            already_paid_minor=already_paid,
            current_method=payload.method,
            current_amount_minor=collected_minor,
            expected_total_minor=int(order.total_minor or 0),
        )
    payment = Payment(
        id=uuid4(),
        order_id=order_id,
        shift_id=order.shift_id,
        recorded_by=tenant.user_id,
        method=payload.method,
        amount_minor=collected_minor,
        tendered_minor=payload.tendered_minor,
        change_minor=(payload.tendered_minor - collected_minor)
        if payload.tendered_minor is not None and payload.method == "cash"
        else None,
        ref_external=payload.ref_external,
        paid_at=now,
    )
    if payload.method == "cash":
        shift.expected_minor = int(shift.expected_minor or 0) + collected_minor
    if finalized:
        await _finalize_order(
            session,
            order=order,
            company_id=tenant.company_id,
            actor_user_id=tenant.user_id,
            at=now,
            payment_method="split" if already_paid > 0 else payload.method,
            payment_breakdown_minor=payment_breakdown_minor,
            final_payment_bundle=[payment],
            loyalty_program=loyalty_program,
        )
    else:
        # A partial payment has no issued bill identity yet. Record it now and
        # leave its immutable Audit snapshot without a future invoice number.
        session.add(payment)
    response = PaymentRead(
        id=payment.id,
        order_id=payment.order_id,
        shift_id=payment.shift_id,
        method=payment.method,
        amount_minor=payment.amount_minor,
        bill_amount_minor=payload.amount_minor,
        tip_minor=tip_minor,
        tendered_minor=payment.tendered_minor,
        change_minor=payment.change_minor,
        ref_external=payment.ref_external,
        paid_at=payment.paid_at,
        order_status=order.status,
        invoice_no=order.invoice_no,
        fiscal_year=order.fiscal_year,
        invoice_issued_at=order.invoice_issued_at,
    )
    # Consumed in the same transaction as Payment + invoice finalization.  If
    # any later flush/commit fails the delete rolls back with the sale, so the
    # cashier can safely retry using the same idempotency key and claim.
    await consume_checkout_claim(session, checkout_claim)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/orders/{order_id}/payment-bundle",
    response_model=PaymentBundleRead,
    status_code=status.HTTP_201_CREATED,
)
async def record_payment_bundle(
    order_id: UUID,
    payload: PaymentBundleCreate,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.write")),
    checkout_claim_token: Annotated[
        str | None,
        Header(alias="X-Checkout-Claim"),
    ] = None,
) -> PaymentBundleRead:
    """Settle one bill across distinct tender rails as one atomic operation."""

    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required for POS writes")
    if tenant.branch_id is None:
        raise BusinessRuleError("token has no branch_id")
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        response = PaymentBundleRead.model_validate(existing_response["body"])
        response.payments = [await _effective_payment_response(session, leg) for leg in response.payments]
        totals = _empty_pos_payment_breakdown()
        for leg in response.payments:
            totals[leg.method] += leg.amount_minor
        response.payment_breakdown_minor = totals
        return response

    loyalty_program = await load_loyalty_program(
        session, company_id=tenant.company_id, company_lock="share"
    )

    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="recording a split payment",
    )
    _require_private_direct_draft_creator(
        order,
        tenant,
        operation="paid",
    )
    if order.status in {"paid", "void", "refunded"}:
        raise BusinessRuleError(f"cannot pay an order in status={order.status}")

    shift = (
        await session.execute(select(Shift).where(Shift.id == order.shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation="recording a split payment",
    )
    if order.branch_id != shift.branch_id or order.terminal_id != shift.terminal_id:
        raise BusinessRuleError("Order branch or terminal does not match its shift.")

    already_paid = await _paid_total(session, order_id)
    due_minor = max(0, int(order.total_minor or 0) - already_paid)
    checkout_claim = await validate_checkout_claim(
        session,
        order=order,
        claimant_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
        paid_minor=already_paid,
        token=checkout_claim_token,
    )
    if due_minor <= 0:
        raise BusinessRuleError(
            "Order balance is zero. Finalize it with the zero-total settlement action; "
            "do not record a payment."
        )
    _validate_confirmed_payment_bundle_balance(
        payload,
        order_total_minor=int(order.total_minor or 0),
        due_minor=due_minor,
    )
    payment_breakdown_minor = await _final_payment_bundle_breakdown(
        session,
        order_id=order_id,
        already_paid_minor=already_paid,
        payments=payload.payments,
        expected_total_minor=int(order.total_minor or 0),
    )

    paid_at = datetime.now(timezone.utc)
    payments = [
        Payment(
            id=uuid4(),
            order_id=order_id,
            shift_id=order.shift_id,
            recorded_by=tenant.user_id,
            method=leg.method,
            amount_minor=leg.amount_minor,
            tendered_minor=leg.tendered_minor,
            change_minor=(leg.tendered_minor - leg.amount_minor)
            if leg.method == "cash" and leg.tendered_minor is not None
            else None,
            ref_external=leg.ref_external,
            paid_at=paid_at,
        )
        for leg in payload.payments
    ]
    cash_amount_minor = sum(
        leg.amount_minor for leg in payload.payments if leg.method == "cash"
    )
    if cash_amount_minor:
        # A cashier may receive more notes and return change, but the drawer's
        # net increase is the cash leg applied to the bill.
        shift.expected_minor = int(shift.expected_minor or 0) + cash_amount_minor

    await _finalize_order(
        session,
        order=order,
        company_id=tenant.company_id,
        actor_user_id=tenant.user_id,
        at=paid_at,
        payment_method="split",
        payment_breakdown_minor=payment_breakdown_minor,
        final_payment_bundle=payments,
        loyalty_program=loyalty_program,
    )
    response = PaymentBundleRead(
        order_id=order.id,
        shift_id=order.shift_id,
        payments=[
            PaymentBundleLegRead(
                id=payment.id,
                method=payment.method,
                amount_minor=payment.amount_minor,
                tendered_minor=payment.tendered_minor,
                change_minor=payment.change_minor,
                ref_external=payment.ref_external,
                paid_at=payment.paid_at,
            )
            for payment in payments
        ],
        total_amount_minor=sum(payment.amount_minor for payment in payments),
        payment_breakdown_minor=payment_breakdown_minor,
        order_status=order.status,
        invoice_no=order.invoice_no,
        fiscal_year=order.fiscal_year,
        invoice_issued_at=order.invoice_issued_at,
    )
    # Claim consumption, every tender row, invoice finalization, outbox event,
    # and the replay receipt share this transaction. Any failure rolls all of
    # them back and leaves the bill payable with the same claim.
    await consume_checkout_claim(session, checkout_claim)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


async def _settle_pos_refund(
    session,
    *,
    refund_request: PosRefundRequest,
    order: Order,
    shift: Shift,
    settled_at: datetime,
    accounting_finalized_at: datetime,
    client_occurred_at: datetime,
    captured_time_reconciled: bool,
    provider_evidence_reconciled: bool | None = None,
    settled_by: UUID,
    idempotency_key: str,
    external_reference: str | None = None,
    provider_settled_at: datetime | None = None,
) -> Refund:
    """Create the immutable financial fact and all side effects exactly once."""
    if int(order.tip_minor or 0) > 0:
        # Refunds reduce the same company-wide Tips Payable balance used by
        # staff payouts. Serialize those two debit paths before settlement so
        # a later payout cannot read tips that this refund already returned.
        await session.execute(
            select(Company.id)
            .where(Company.id == refund_request.company_id)
            .with_for_update(key_share=True)
        )
    paid_total = await _paid_total(session, order.id)
    refunded_before = await _refunded_total(session, order.id)
    amount = int(refund_request.amount_minor)
    if refund_request.settlement_method == "cash":
        if external_reference is not None or provider_settled_at is not None:
            raise BusinessRuleError(
                "Cash refund settlement cannot contain external provider evidence."
            )
    elif not external_reference or provider_settled_at is None:
        raise BusinessRuleError(
            "Provider refund settlement requires its external reference and exact completion time."
        )

    receipt_no, receipt_fiscal_year = await _allocate_pos_refund_receipt(
        session,
        company_id=refund_request.company_id,
        branch_id=refund_request.branch_id,
        occurred_at=settled_at,
    )
    refund_id = uuid4()
    customer_spend_reconciled = order.customer_id is None

    if refund_request.settlement_method == "cash":
        shift.expected_minor = int(shift.expected_minor or 0) - amount

    # Once value has physically moved, the immutable settlement must not roll
    # back because an ancillary LTV record drifted. Forward orders normally
    # reconcile here; legacy/deleted/inconsistent customers are explicitly
    # flagged for owner repair while the real refund remains recorded.
    if order.customer_id is not None:
        customer = await session.get(Customer, order.customer_id, with_for_update=True)
        if customer is not None and customer.company_id == refund_request.company_id:
            current_spend = int(customer.total_spent_minor or 0)
            if current_spend >= amount:
                customer.total_spent_minor = current_spend - amount
                customer_spend_reconciled = True
            else:
                # Never hide pre-existing LTV drift by flooring the accumulator
                # and claiming success. The payout remains immutable and the
                # owner reconciliation queue derives an authoritative balance
                # from normalized payment/refund facts.
                customer_spend_reconciled = False

    # Keep the Refund pending while loyalty derives its state.  The no-autoflush
    # boundary prevents a placeholder state from becoming immutable.  Once the
    # final state is assigned we flush this parent explicitly, before the
    # pending adjustment's FK/DB guard needs to read it.
    refund = Refund(
        id=refund_id,
        request_id=refund_request.id,
        order_id=order.id,
        company_id=refund_request.company_id,
        branch_id=refund_request.branch_id,
        terminal_id=refund_request.terminal_id,
        settlement_shift_id=shift.id,
        approved_by=refund_request.approved_by,
        manager_override_user_id=refund_request.manager_override_user_id,
        reason_code=refund_request.reason_code,
        amount_minor=amount,
        mode=refund_request.mode,
        settlement_method=refund_request.settlement_method,
        settled_at=settled_at,
        settled_by=settled_by,
        external_reference=external_reference,
        provider_settled_at=provider_settled_at,
        client_occurred_at=client_occurred_at,
        captured_time_reconciled=captured_time_reconciled,
        provider_evidence_reconciled=provider_evidence_reconciled,
        settlement_idempotency_key=idempotency_key,
        receipt_no=receipt_no,
        receipt_fiscal_year=receipt_fiscal_year,
        receipt_issued_at=accounting_finalized_at,
        customer_spend_reconciled=customer_spend_reconciled,
        loyalty_reconciliation_state="legacy_unknown",
        note=refund_request.note,
    )
    session.add(refund)
    with session.no_autoflush:
        loyalty_reconciliation_state = await apply_refund_loyalty_adjustment(
            session,
            refund_id=refund_id,
            order=order,
            company_id=refund_request.company_id,
            paid_total_minor=paid_total,
            cumulative_refunded_minor=refunded_before + amount,
            at=accounting_finalized_at,
        )
    refund.loyalty_reconciliation_state = loyalty_reconciliation_state

    if refunded_before + amount >= paid_total:
        order.status = "refunded"
    await session.flush([refund])

    company = await session.get(Company, refund.company_id)
    if (
        company is not None
        and company.deleted_at is None
        and company.google_sheets_mirror_enabled is True
        and company.google_sheets_webhook_url
        and company.google_sheets_signing_secret_ciphertext
        and company.google_sheets_configured_at is not None
    ):
        branch = await session.get(Branch, refund.branch_id)
        actor = await session.get(User, settled_by)
        await enqueue_google_sheets_event_if_enabled(
            session,
            company_id=refund.company_id,
            event_type="pos.refund.settled",
            source_type="pos_refund",
            source_id=str(refund.id),
            source_revision="settled-v1",
            occurred_at=settled_at,
            payload={
                "branch": branch.name if branch else str(refund.branch_id),
                "reference": refund.receipt_no or order.invoice_no or str(refund.id),
                "description": f"POS refund · {order.invoice_no or order.id}",
                "customer": "",
                "quantity": 1,
                "amount_minor": -amount,
                "payment_method": refund.settlement_method,
                "actor": actor.name if actor else "",
                "status": "settled",
                "currency": company.currency,
                "refund_id": str(refund.id),
                "order_id": str(order.id),
                "branch_id": str(refund.branch_id),
                "shift_id": str(refund.settlement_shift_id),
                "receipt_fiscal_year": refund.receipt_fiscal_year or "",
            },
        )

    # A monetary refund is not proof that prepared food or consumed gaming
    # inventory returned to stock. Inventory reversal requires a separate,
    # item-level disposition workflow; never inflate stock automatically here.
    return refund


async def _locked_pos_refund_context(
    session,
    *,
    refund_request_id: UUID,
    payload_shift_id: UUID,
    tenant: TenantContext,
    operation: str,
    require_shift_actor: bool = True,
) -> tuple[Order, Shift, PosRefundRequest]:
    """Lock Order -> Shift -> request, the canonical refund lock order."""
    preflight = (
        await session.execute(
            select(PosRefundRequest.order_id, PosRefundRequest.shift_id).where(
                PosRefundRequest.id == refund_request_id,
                PosRefundRequest.company_id == tenant.company_id,
            )
        )
    ).one_or_none()
    if preflight is None:
        raise NotFoundError("POS refund request not found")
    order_id, stored_shift_id = preflight
    if stored_shift_id != payload_shift_id:
        raise BusinessRuleError(
            "This refund belongs to a different shift. Return to the exact terminal "
            "and shift that accepted it; no drawer was changed."
        )
    order = (
        await session.execute(select(Order).where(Order.id == order_id).with_for_update())
    ).scalar_one_or_none()
    order = require_operational_order(
        order,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation=operation,
    )
    shift = (
        await session.execute(select(Shift).where(Shift.id == payload_shift_id).with_for_update())
    ).scalar_one_or_none()
    shift = require_open_operational_shift(
        shift,
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        operation=operation,
    )
    if require_shift_actor:
        require_shift_opener(
            shift,
            user_id=tenant.user_id,
            protected_access=tenant.protected_access,
            operation=operation,
        )
    refund_request = (
        await session.execute(
            select(PosRefundRequest)
            .where(
                PosRefundRequest.id == refund_request_id,
                PosRefundRequest.company_id == tenant.company_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if refund_request is None:
        raise NotFoundError("POS refund request not found")
    if (
        refund_request.order_id != order.id
        or refund_request.shift_id != shift.id
        or refund_request.branch_id != shift.branch_id
        or refund_request.terminal_id != shift.terminal_id
    ):
        raise BusinessRuleError(
            "Refund, order, and shift provenance do not match. Nothing was posted; "
            "a protected owner must review the audit trail."
        )
    return order, shift, refund_request


async def _pos_refund_state_rows(
    session,
    *,
    refund_request_id: UUID,
) -> tuple[
    PosRefundCashHandoff | None,
    PosRefundCashHandoffCompletion | None,
    PosRefundProviderPayoutStart | None,
    PosRefundProviderSettlement | None,
    Refund | None,
    PosRefundWithdrawal | None,
]:
    handoff = (
        await session.execute(
            select(PosRefundCashHandoff).where(
                PosRefundCashHandoff.refund_request_id == refund_request_id
            )
        )
    ).scalar_one_or_none()
    cash_completion = (
        await session.execute(
            select(PosRefundCashHandoffCompletion).where(
                PosRefundCashHandoffCompletion.refund_request_id == refund_request_id
            )
        )
    ).scalar_one_or_none()
    provider_start = (
        await session.execute(
            select(PosRefundProviderPayoutStart).where(
                PosRefundProviderPayoutStart.refund_request_id == refund_request_id
            )
        )
    ).scalar_one_or_none()
    provider_completion = (
        await session.execute(
            select(PosRefundProviderSettlement).where(
                PosRefundProviderSettlement.refund_request_id == refund_request_id
            )
        )
    ).scalar_one_or_none()
    refund = (
        await session.execute(select(Refund).where(Refund.request_id == refund_request_id))
    ).scalar_one_or_none()
    withdrawal = (
        await session.execute(
            select(PosRefundWithdrawal).where(
                PosRefundWithdrawal.refund_request_id == refund_request_id
            )
        )
    ).scalar_one_or_none()
    return (
        handoff,
        cash_completion,
        provider_start,
        provider_completion,
        refund,
        withdrawal,
    )


@router.post("/orders/{order_id}/refunds", status_code=status.HTTP_201_CREATED)
async def issue_refund(
    order_id: UUID,
    payload: RefundCreate,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund")),
) -> dict:
    """Reject the unsafe pre-0034 one-call refund contract.

    Keeping the route produces an actionable upgrade response instead of a 404,
    but it must never book a payout before physical cash handover.
    """
    raise BusinessRuleError(
        "This refund screen is from an older app and cannot safely record cash "
        "handover. Update D Company ERP, reopen Refunds, and create a recoverable "
        "refund request. No refund or drawer movement was recorded."
    )


@router.post(
    "/refund-requests",
    response_model=PosRefundRequestRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_pos_refund_request(
    payload: PosRefundRequestCreate,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund")),
) -> PosRefundRequestRead:
    """Reserve a refund without moving cash or provider money."""
    if tenant.terminal_id is None or tenant.branch_id is None:
        raise BusinessRuleError(
            "Select this tablet's branch and terminal, then open its shift before "
            "creating a refund."
        )
    if payload.manager_override_user_id is not None:
        raise BusinessRuleError(
            "A refund client cannot name its own manager approver. Sign in with an "
            "authorised account and create the request again; no refund was recorded."
        )
    clean_reason_code = payload.reason_code.strip()
    if not clean_reason_code:
        raise BusinessRuleError(
            "Choose a refund reason before authorising the payout. No refund was recorded."
        )
    header_action_id = (request.headers.get("X-Client-Action-Id") or "").strip()
    if not header_action_id:
        raise BusinessRuleError(
            "X-Client-Action-Id is required for refund audit provenance. Update the "
            "app and retry; no refund was recorded."
        )
    if header_action_id != payload.client_action_id:
        raise BusinessRuleError(
            "The saved refund action ID does not match its audit provenance. Nothing was posted."
        )
    clean_external_ref = payload.external_reference.strip() if payload.external_reference else None
    if clean_external_ref is not None or payload.provider_settled_at is not None:
        raise BusinessRuleError(
            "Reserve the refund with the server before moving money. Do not include "
            "cash-handover or provider-completion evidence in the request; use the "
            "separate settlement step after this request is accepted."
        )
    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return PosRefundRequestRead.model_validate(replay["body"])

    refund_request, order = await prepare_pos_refund_request(
        session, tenant=tenant, payload=payload, idempotency_key=idempotency_key,
    )
    handoff, cash_completion, provider_start, provider_completion, refund, withdrawal = (
        await _pos_refund_state_rows(session, refund_request_id=refund_request.id)
    )
    response = _pos_refund_request_read(
        refund_request, order=order, handoff=handoff, cash_completion=cash_completion,
        provider_start=provider_start, provider_completion=provider_completion,
        refund=refund, withdrawal=withdrawal,
    )
    await store_response(
        session, key=idempotency_key, status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/refund-requests/{refund_request_id}/begin-cash-handoff",
    response_model=PosRefundRequestRead,
    status_code=status.HTTP_201_CREATED,
)
async def begin_pos_cash_refund_handoff(
    refund_request_id: UUID,
    payload: PosRefundHandoffRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund")),
) -> PosRefundRequestRead:
    if not payload.ready_to_handover:
        raise BusinessRuleError(
            "Confirm that the customer and amount are verified before opening the "
            "cash handover step."
        )
    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return PosRefundRequestRead.model_validate(replay["body"])
    order, shift, refund_request = await _locked_pos_refund_context(
        session,
        refund_request_id=refund_request_id,
        payload_shift_id=payload.shift_id,
        tenant=tenant,
        operation="begin this cash refund handover",
    )
    if refund_request.settlement_method != "cash":
        raise BusinessRuleError(
            "This refund was completed on a non-cash rail and has no drawer handover."
        )
    if int(refund_request.amount_minor) != payload.expected_amount_minor:
        raise BusinessRuleError(
            "The accepted refund amount changed on this screen. Refresh before "
            "touching drawer cash."
        )
    (
        handoff,
        cash_completion,
        provider_start,
        provider_completion,
        refund,
        withdrawal,
    ) = await _pos_refund_state_rows(session, refund_request_id=refund_request.id)
    if (
        cash_completion is not None
        or provider_completion is not None
        or refund is not None
        or withdrawal is not None
    ):
        response = _pos_refund_request_read(
            refund_request,
            order=order,
            handoff=handoff,
            cash_completion=cash_completion,
            provider_start=provider_start,
            provider_completion=provider_completion,
            refund=refund,
            withdrawal=withdrawal,
        )
    else:
        if handoff is not None and handoff.started_by != tenant.user_id:
            starter = await session.get(User, handoff.started_by)
            starter_name = starter.name if starter is not None else "another employee"
            raise BusinessRuleError(
                f"{starter_name} already started this cash handover. Ask them to finish "
                "it, or ask a protected owner to take over after checking the customer "
                "and drawer. Do not hand over cash a second time."
            )
        other_pos_reserved = await _unresolved_pos_refund_total(
            session,
            shift_id=shift.id,
            cash_only=True,
            exclude_request_id=refund_request.id,
        )
        membership_reserved = await _unresolved_membership_cash_refund_total(
            session, shift_id=shift.id
        )
        available_drawer = int(shift.expected_minor or 0) - other_pos_reserved - membership_reserved
        if int(refund_request.amount_minor) > available_drawer:
            raise BusinessRuleError(
                "The drawer no longer has enough expected cash. Do not hand over "
                "money; resolve earlier refund tasks or withdraw this request."
            )
        if order.customer_id is not None:
            customer = await session.get(Customer, order.customer_id, with_for_update=True)
            if customer is None or customer.company_id != tenant.company_id:
                raise BusinessRuleError(
                    "The order's linked customer is unavailable. Do not hand over "
                    "cash until a protected owner repairs the customer link."
                )
            pending_pos = await _unresolved_pos_refund_total(session, customer_id=customer.id)
            pending_memberships = await _unresolved_membership_refund_total_for_customer(
                session, customer_id=customer.id
            )
            if int(customer.total_spent_minor or 0) < (pending_pos + pending_memberships):
                raise BusinessRuleError(
                    "Customer lifetime spend no longer covers accepted refund tasks. "
                    "Do not hand over cash; a protected owner must reconcile LTV."
                )
        if handoff is None:
            handoff = PosRefundCashHandoff(
                id=uuid4(),
                company_id=tenant.company_id,
                refund_request_id=refund_request.id,
                branch_id=shift.branch_id,
                terminal_id=shift.terminal_id,
                shift_id=shift.id,
                started_at=datetime.now(timezone.utc),
                started_by=tenant.user_id,
                idempotency_key=idempotency_key,
            )
            session.add(handoff)
            await session.flush()
        response = _pos_refund_request_read(refund_request, order=order, handoff=handoff)
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/refund-requests/{refund_request_id}/settle-cash",
    response_model=PosRefundRequestRead,
    status_code=status.HTTP_201_CREATED,
)
async def settle_pos_cash_refund(
    refund_request_id: UUID,
    payload: PosRefundCashSettlementRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund")),
) -> PosRefundRequestRead:
    """Durably record cash movement; accounting is a separate safe retry."""
    if not payload.cash_handed_over:
        raise BusinessRuleError(
            "Only confirm settlement after the customer physically receives the cash."
        )
    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return PosRefundRequestRead.model_validate(replay["body"])
    order, shift, refund_request = await _locked_pos_refund_context(
        session,
        refund_request_id=refund_request_id,
        payload_shift_id=payload.shift_id,
        tenant=tenant,
        operation="record this completed POS cash handover",
    )
    if refund_request.settlement_method != "cash":
        raise BusinessRuleError("This refund used a non-cash rail and cannot change the drawer.")
    if int(refund_request.amount_minor) != payload.expected_amount_minor:
        raise BusinessRuleError(
            "The server-confirmed cash amount differs from this handover screen. "
            "Keep the recoverable task open, verify the customer and drawer, and "
            "refresh before recording the outcome; do not hand over cash again."
        )
    (
        handoff,
        cash_completion,
        provider_start,
        provider_completion,
        existing_refund,
        withdrawal,
    ) = await _pos_refund_state_rows(session, refund_request_id=refund_request.id)
    if existing_refund is not None:
        response = _pos_refund_request_read(
            refund_request,
            order=order,
            handoff=handoff,
            cash_completion=cash_completion,
            provider_start=provider_start,
            provider_completion=provider_completion,
            refund=existing_refund,
        )
    else:
        if withdrawal is not None:
            raise BusinessRuleError(
                "This refund request was withdrawn because no cash was handed over. "
                "It cannot be settled afterward."
            )
        if handoff is None:
            raise BusinessRuleError(
                "Start the server-confirmed cash handover before touching drawer cash. "
                "This prevents a restart from paying the customer twice."
            )
        if tenant.user_id != handoff.started_by and not tenant.protected_access:
            starter = await session.get(User, handoff.started_by)
            starter_name = starter.name if starter is not None else "another employee"
            raise ForbiddenError(
                f"{starter_name} started this cash handover. They must record whether "
                "cash reached the customer, or a protected owner must take over after "
                "checking the customer and drawer."
            )
        if cash_completion is None:
            server_now = datetime.now(timezone.utc)
            client_occurred_at, captured_time_reconciled = (
                _captured_pos_financial_evidence_after_value_moved(
                    request=request,
                    occurred_at=payload.settled_at,
                    earliest_server_at=handoff.started_at,
                    server_now=server_now,
                )
            )
            # Do not perform receipt allocation, drawer mutation, LTV mutation,
            # or other fallible accounting work in this transaction.  Once this
            # response commits, every device can recover the real cash movement.
            cash_completion = PosRefundCashHandoffCompletion(
                id=uuid4(),
                company_id=tenant.company_id,
                refund_request_id=refund_request.id,
                branch_id=shift.branch_id,
                terminal_id=shift.terminal_id,
                shift_id=shift.id,
                handed_over_at=client_occurred_at,
                recorded_at=server_now,
                recorded_by=tenant.user_id,
                captured_time_reconciled=captured_time_reconciled,
                idempotency_key=idempotency_key,
            )
            session.add(cash_completion)
            await session.flush()
        response = _pos_refund_request_read(
            refund_request,
            order=order,
            handoff=handoff,
            cash_completion=cash_completion,
            provider_start=provider_start,
            provider_completion=provider_completion,
        )
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/refund-requests/{refund_request_id}/finalize-cash",
    response_model=PosRefundRequestRead,
    status_code=status.HTTP_201_CREATED,
)
async def finalize_pos_cash_refund(
    refund_request_id: UUID,
    payload: PosRefundAccountingFinalizationRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund")),
) -> PosRefundRequestRead:
    """Materialize accounting from an already committed cash-movement fact."""
    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return PosRefundRequestRead.model_validate(replay["body"])
    order, shift, refund_request = await _locked_pos_refund_context(
        session,
        refund_request_id=refund_request_id,
        payload_shift_id=payload.shift_id,
        tenant=tenant,
        operation="finalize accounting for this completed POS cash handover",
    )
    if refund_request.settlement_method != "cash":
        raise BusinessRuleError("This is not a cash refund task.")
    if int(refund_request.amount_minor) != payload.expected_amount_minor:
        raise BusinessRuleError(
            "The completed cash amount differs from this accounting screen. Refresh "
            "the recoverable task; do not hand over cash again."
        )
    (
        handoff,
        cash_completion,
        provider_start,
        provider_completion,
        existing_refund,
        withdrawal,
    ) = await _pos_refund_state_rows(session, refund_request_id=refund_request.id)
    if existing_refund is not None:
        response = _pos_refund_request_read(
            refund_request,
            order=order,
            handoff=handoff,
            cash_completion=cash_completion,
            provider_start=provider_start,
            provider_completion=provider_completion,
            refund=existing_refund,
        )
    else:
        if withdrawal is not None:
            raise BusinessRuleError(
                "This task was resolved as unpaid and cannot be finalized. A protected "
                "owner must inspect the conflicting evidence."
            )
        if cash_completion is None:
            raise BusinessRuleError(
                "No durable cash-handover confirmation exists. Record whether the "
                "customer received cash before finalizing accounting."
            )
        if tenant.user_id != cash_completion.recorded_by and not tenant.protected_access:
            recorder = await session.get(User, cash_completion.recorded_by)
            recorder_name = recorder.name if recorder is not None else "another employee"
            raise ForbiddenError(
                f"{recorder_name} recorded this cash handover. They must finish its "
                "accounting, or a protected owner must explicitly take over."
            )
        finalized_at = datetime.now(timezone.utc)
        refund = await _settle_pos_refund(
            session,
            refund_request=refund_request,
            order=order,
            shift=shift,
            # Accounting follows the immutable server time at which value was
            # recorded as moved, not a later retry/finalization time. The
            # customer's device time remains separate evidence below.
            settled_at=cash_completion.recorded_at,
            accounting_finalized_at=finalized_at,
            client_occurred_at=cash_completion.handed_over_at,
            captured_time_reconciled=cash_completion.captured_time_reconciled,
            settled_by=tenant.user_id,
            idempotency_key=idempotency_key,
        )
        await session.flush()
        response = _pos_refund_request_read(
            refund_request,
            order=order,
            handoff=handoff,
            cash_completion=cash_completion,
            provider_start=provider_start,
            provider_completion=provider_completion,
            refund=refund,
        )
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/refund-requests/{refund_request_id}/withdraw-cash",
    response_model=PosRefundRequestRead,
    status_code=status.HTTP_201_CREATED,
)
async def withdraw_pos_cash_refund(
    refund_request_id: UUID,
    payload: PosRefundWithdrawalRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund")),
) -> PosRefundRequestRead:
    if not tenant.protected_access:
        raise ForbiddenError("Only a protected owner may withdraw an accepted POS cash refund.")
    if not payload.cash_not_handed_over:
        raise BusinessRuleError(
            "Withdraw only when no cash reached the customer. If cash left the "
            "drawer, confirm settlement instead."
        )
    clean_reason = payload.reason.strip()
    if len(clean_reason) < 3:
        raise BusinessRuleError("Explain why the accepted cash refund was not paid.")
    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return PosRefundRequestRead.model_validate(replay["body"])
    order, shift, refund_request = await _locked_pos_refund_context(
        session,
        refund_request_id=refund_request_id,
        payload_shift_id=payload.shift_id,
        tenant=tenant,
        operation="withdraw this unpaid POS cash refund",
    )
    if refund_request.settlement_method != "cash":
        raise BusinessRuleError(
            "A completed non-cash provider refund cannot be withdrawn in the ERP."
        )
    if int(refund_request.amount_minor) != payload.expected_amount_minor:
        raise BusinessRuleError(
            "The accepted amount differs from this withdrawal. Refresh the task."
        )
    (
        handoff,
        cash_completion,
        provider_start,
        provider_completion,
        refund,
        withdrawal,
    ) = await _pos_refund_state_rows(session, refund_request_id=refund_request.id)
    if refund is not None:
        raise BusinessRuleError(
            "This refund is already settled and cannot be withdrawn. No second "
            "drawer movement was made."
        )
    if cash_completion is not None:
        raise BusinessRuleError(
            "Cash was already recorded as handed to the customer. This task cannot be "
            "withdrawn; finish its accounting and do not pay again."
        )
    if handoff is not None and withdrawal is None:
        raise BusinessRuleError(
            "Cash handover is already in progress. It cannot be simply withdrawn "
            "while another employee may be paying the customer. The employee who "
            "started it, or a protected owner, must use Resolve handover only after "
            "confirming the customer received no cash and the drawer is unchanged."
        )
    if withdrawal is None:
        withdrawn_at = _validated_pos_financial_time(
            request=request,
            occurred_at=payload.withdrawn_at,
            shift=shift,
            now=datetime.now(timezone.utc),
            action_name="POS refund withdrawal",
        )
        if withdrawn_at < refund_request.accepted_at:
            raise BusinessRuleError(
                "The withdrawal time predates this accepted refund. Refresh the task "
                "and confirm again; no refund or drawer movement was recorded."
            )
        withdrawal = PosRefundWithdrawal(
            id=uuid4(),
            company_id=tenant.company_id,
            refund_request_id=refund_request.id,
            branch_id=shift.branch_id,
            terminal_id=shift.terminal_id,
            shift_id=shift.id,
            resolution="cash_not_handed_over",
            reason=clean_reason,
            withdrawn_at=withdrawn_at,
            withdrawn_by=tenant.user_id,
            idempotency_key=idempotency_key,
        )
        session.add(withdrawal)
        await session.flush()
    response = _pos_refund_request_read(
        refund_request,
        order=order,
        handoff=handoff,
        cash_completion=cash_completion,
        provider_start=provider_start,
        provider_completion=provider_completion,
        withdrawal=withdrawal,
    )
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/refund-requests/{refund_request_id}/resolve-cash-handoff",
    response_model=PosRefundRequestRead,
    status_code=status.HTTP_201_CREATED,
)
async def resolve_pos_cash_refund_handoff(
    refund_request_id: UUID,
    payload: PosRefundCashHandoffResolutionRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund")),
) -> PosRefundRequestRead:
    """Resolve a started handoff only after staff verify that no cash moved."""
    if not payload.cash_not_handed_over or not payload.drawer_unchanged:
        raise BusinessRuleError(
            "Resolve a started handover only after confirming both that the customer "
            "received no cash and that the physical drawer is unchanged."
        )
    clean_reason = payload.reason.strip()
    if len(clean_reason) < 3:
        raise BusinessRuleError("Explain why the started cash handover was abandoned.")
    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return PosRefundRequestRead.model_validate(replay["body"])
    order, shift, refund_request = await _locked_pos_refund_context(
        session,
        refund_request_id=refund_request_id,
        payload_shift_id=payload.shift_id,
        tenant=tenant,
        operation="resolve this started POS cash handover",
    )
    if refund_request.settlement_method != "cash":
        raise BusinessRuleError("This is not a cash refund handover.")
    if int(refund_request.amount_minor) != payload.expected_amount_minor:
        raise BusinessRuleError(
            "The accepted amount differs from this resolution. Refresh the task."
        )
    (
        handoff,
        cash_completion,
        provider_start,
        provider_completion,
        refund,
        withdrawal,
    ) = await _pos_refund_state_rows(session, refund_request_id=refund_request.id)
    if handoff is None:
        raise BusinessRuleError(
            "No cash handover was started. Use Withdraw accepted refund instead."
        )
    if tenant.user_id != handoff.started_by and not tenant.protected_access:
        raise ForbiddenError(
            "This cash handover was started by another employee. That employee or a "
            "protected owner must resolve it after checking the customer and drawer."
        )
    if refund is not None:
        raise BusinessRuleError(
            "This cash refund is already settled. The drawer movement remains recorded."
        )
    if cash_completion is not None:
        raise BusinessRuleError(
            "Cash was already recorded as handed to the customer. This handover cannot "
            "be resolved as abandoned; finish its accounting and do not pay again."
        )
    if withdrawal is None:
        resolved_at = _validated_pos_financial_time(
            request=request,
            occurred_at=payload.resolved_at,
            shift=shift,
            now=datetime.now(timezone.utc),
            action_name="POS cash handover resolution",
        )
        if resolved_at < handoff.started_at:
            raise BusinessRuleError(
                "The resolution time predates the server-confirmed cash handover. "
                "Refresh the task and verify the customer and drawer again."
            )
        withdrawal = PosRefundWithdrawal(
            id=uuid4(),
            company_id=tenant.company_id,
            refund_request_id=refund_request.id,
            branch_id=shift.branch_id,
            terminal_id=shift.terminal_id,
            shift_id=shift.id,
            resolution="cash_handoff_abandoned",
            reason=clean_reason,
            withdrawn_at=resolved_at,
            withdrawn_by=tenant.user_id,
            idempotency_key=idempotency_key,
        )
        session.add(withdrawal)
        await session.flush()
    response = _pos_refund_request_read(
        refund_request,
        order=order,
        handoff=handoff,
        cash_completion=cash_completion,
        provider_start=provider_start,
        provider_completion=provider_completion,
        withdrawal=withdrawal,
    )
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/refund-requests/{refund_request_id}/begin-provider-payout",
    response_model=PosRefundRequestRead,
    status_code=status.HTTP_201_CREATED,
)
async def begin_pos_provider_refund_payout(
    refund_request_id: UUID,
    payload: PosRefundProviderPayoutStartRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund")),
) -> PosRefundRequestRead:
    """Create the durable in-progress fact before staff touch a provider app."""
    if not payload.ready_to_start_provider_payout:
        raise BusinessRuleError(
            "Confirm the customer, amount, and original provider rail before "
            "starting the external payout."
        )
    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return PosRefundRequestRead.model_validate(replay["body"])
    order, shift, refund_request = await _locked_pos_refund_context(
        session,
        refund_request_id=refund_request_id,
        payload_shift_id=payload.shift_id,
        tenant=tenant,
        operation="begin this provider POS refund payout",
    )
    if refund_request.settlement_method == "cash":
        raise BusinessRuleError(
            "This is a cash refund. Use the server-confirmed drawer handover flow."
        )
    if int(refund_request.amount_minor) != payload.expected_amount_minor:
        raise BusinessRuleError(
            "The accepted amount differs from this provider task. Refresh before "
            "opening the provider app."
        )
    (
        handoff,
        cash_completion,
        provider_start,
        provider_completion,
        refund,
        withdrawal,
    ) = await _pos_refund_state_rows(session, refund_request_id=refund_request.id)
    if handoff is not None:
        raise BusinessRuleError(
            "This provider refund has inconsistent cash-handover provenance. A "
            "protected owner must review it."
        )
    if provider_completion is not None or refund is not None or withdrawal is not None:
        response = _pos_refund_request_read(
            refund_request,
            order=order,
            cash_completion=cash_completion,
            provider_start=provider_start,
            provider_completion=provider_completion,
            refund=refund,
            withdrawal=withdrawal,
        )
    else:
        if provider_start is not None and provider_start.started_by != tenant.user_id:
            starter = await session.get(User, provider_start.started_by)
            starter_name = starter.name if starter is not None else "another employee"
            raise BusinessRuleError(
                f"{starter_name} already started this provider payout. Ask them to "
                "finish it, or ask a protected owner to take over after checking the "
                "provider. Do not start a second payout."
            )
        # Revalidate the shared LTV reservation immediately before the external
        # action. After this point the immutable settlement must be recorded
        # even if an ancillary accumulator drifts.
        if order.customer_id is not None:
            customer = await session.get(Customer, order.customer_id, with_for_update=True)
            if customer is None or customer.company_id != tenant.company_id:
                raise BusinessRuleError(
                    "The order's linked customer is unavailable. Do not start the "
                    "provider payout until a protected owner repairs it."
                )
            pending_pos = await _unresolved_pos_refund_total(session, customer_id=customer.id)
            pending_memberships = await _unresolved_membership_refund_total_for_customer(
                session, customer_id=customer.id
            )
            if int(customer.total_spent_minor or 0) < (pending_pos + pending_memberships):
                raise BusinessRuleError(
                    "Customer lifetime spend no longer covers accepted refund tasks. "
                    "Do not start the provider payout; a protected owner must "
                    "reconcile LTV first."
                )
        if provider_start is None:
            provider_start = PosRefundProviderPayoutStart(
                id=uuid4(),
                company_id=tenant.company_id,
                refund_request_id=refund_request.id,
                branch_id=shift.branch_id,
                terminal_id=shift.terminal_id,
                shift_id=shift.id,
                started_at=datetime.now(timezone.utc),
                started_by=tenant.user_id,
                idempotency_key=idempotency_key,
            )
            session.add(provider_start)
            await session.flush()
        response = _pos_refund_request_read(
            refund_request,
            order=order,
            provider_start=provider_start,
        )
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/refund-requests/{refund_request_id}/settle-provider",
    response_model=PosRefundRequestRead,
    status_code=status.HTTP_201_CREATED,
)
async def settle_pos_provider_refund(
    refund_request_id: UUID,
    payload: PosRefundProviderSettlementRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund")),
) -> PosRefundRequestRead:
    """Durably capture provider completion before accounting finalization."""
    if not payload.provider_completed:
        raise BusinessRuleError(
            "Confirm provider completion only after the card/UPI/QR/wallet service "
            "returns a successful reference."
        )
    clean_reference = payload.external_reference.strip()
    if not clean_reference:
        raise BusinessRuleError(
            "Enter the provider's successful refund reference before settlement."
        )
    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return PosRefundRequestRead.model_validate(replay["body"])
    order, shift, refund_request = await _locked_pos_refund_context(
        session,
        refund_request_id=refund_request_id,
        payload_shift_id=payload.shift_id,
        tenant=tenant,
        operation="settle this provider POS refund",
    )
    if refund_request.settlement_method == "cash":
        raise BusinessRuleError(
            "This is a cash refund. Use the server-confirmed drawer handover flow."
        )
    if int(refund_request.amount_minor) != payload.expected_amount_minor:
        raise BusinessRuleError(
            "The server-confirmed provider amount differs from this payout screen. "
            "Keep the recoverable task open, verify the provider, and refresh before "
            "recording the outcome; do not perform another payout."
        )
    (
        handoff,
        cash_completion,
        provider_start,
        provider_completion,
        existing_refund,
        withdrawal,
    ) = await _pos_refund_state_rows(session, refund_request_id=refund_request.id)
    if handoff is not None:
        raise BusinessRuleError(
            "This provider refund has inconsistent cash-handover provenance. A "
            "protected owner must review it; nothing new was posted."
        )
    if withdrawal is not None:
        raise BusinessRuleError(
            "This provider refund reservation was withdrawn because no provider "
            "payout occurred. It cannot be settled afterward."
        )
    if provider_start is None:
        raise BusinessRuleError(
            "The server has not opened this provider payout. Return to the refund "
            "task and press Start provider payout while online before moving money."
        )
    if tenant.user_id != provider_start.started_by and not tenant.protected_access:
        starter = await session.get(User, provider_start.started_by)
        starter_name = starter.name if starter is not None else "another employee"
        raise ForbiddenError(
            f"{starter_name} started this provider payout. They must record the "
            "provider outcome, or a protected owner must take over after checking the "
            "provider. Do not start or report a second payout."
        )

    server_now = datetime.now(timezone.utc)
    provider_settled_at, captured_time_reconciled = (
        _captured_pos_financial_evidence_after_value_moved(
            request=request,
            occurred_at=payload.provider_settled_at,
            earliest_server_at=provider_start.started_at,
            server_now=server_now,
        )
    )
    if provider_completion is not None and (
        provider_completion.external_reference != clean_reference
        or provider_completion.provider_settled_at != provider_settled_at
    ):
        raise BusinessRuleError(
            "This provider payout already has different immutable completion "
            "evidence. Open the existing task and do not perform another payout."
        )
    if existing_refund is not None:
        response = _pos_refund_request_read(
            refund_request,
            order=order,
            cash_completion=cash_completion,
            provider_start=provider_start,
            provider_completion=provider_completion,
            refund=existing_refund,
        )
    else:
        if provider_completion is None:
            # A provider can return short or reused opaque tokens. After value
            # moved, never reject and lose the completion fact: serialize the
            # evidence check, store it, and flag duplicates for owner review.
            provider_lock_key = (
                f"pos-refund-provider:{tenant.company_id}:"
                f"{refund_request.settlement_method}:{clean_reference}"
            )
            await session.execute(
                select(func.pg_advisory_xact_lock(func.hashtextextended(provider_lock_key, 0)))
            )
            duplicate_reference_count = int(
                (
                    await session.execute(
                        select(func.count(PosRefundProviderSettlement.id)).where(
                            PosRefundProviderSettlement.company_id == tenant.company_id,
                            PosRefundProviderSettlement.settlement_method
                            == refund_request.settlement_method,
                            PosRefundProviderSettlement.external_reference == clean_reference,
                        )
                    )
                ).scalar_one()
                or 0
            )
            provider_completion = PosRefundProviderSettlement(
                id=uuid4(),
                company_id=tenant.company_id,
                refund_request_id=refund_request.id,
                branch_id=shift.branch_id,
                terminal_id=shift.terminal_id,
                shift_id=shift.id,
                settlement_method=refund_request.settlement_method,
                external_reference=clean_reference,
                provider_settled_at=provider_settled_at,
                settled_by=tenant.user_id,
                captured_time_reconciled=captured_time_reconciled,
                provider_evidence_reconciled=(
                    len(clean_reference) >= 3 and duplicate_reference_count == 0
                ),
                idempotency_key=idempotency_key,
            )
            session.add(provider_completion)
            # No receipt allocation, LTV mutation, or Refund insert belongs in
            # this transaction.  A successful response commits the external
            # outcome so restart/reinstall recovery is server-backed.
            await session.flush()
        response = _pos_refund_request_read(
            refund_request,
            order=order,
            cash_completion=cash_completion,
            provider_start=provider_start,
            provider_completion=provider_completion,
        )
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/refund-requests/{refund_request_id}/finalize-provider",
    response_model=PosRefundRequestRead,
    status_code=status.HTTP_201_CREATED,
)
async def finalize_pos_provider_refund(
    refund_request_id: UUID,
    payload: PosRefundAccountingFinalizationRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund")),
) -> PosRefundRequestRead:
    """Materialize accounting from an already committed provider outcome."""
    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return PosRefundRequestRead.model_validate(replay["body"])
    order, shift, refund_request = await _locked_pos_refund_context(
        session,
        refund_request_id=refund_request_id,
        payload_shift_id=payload.shift_id,
        tenant=tenant,
        operation="finalize accounting for this completed provider POS refund",
    )
    if refund_request.settlement_method == "cash":
        raise BusinessRuleError("This is not a provider refund task.")
    if int(refund_request.amount_minor) != payload.expected_amount_minor:
        raise BusinessRuleError(
            "The completed provider amount differs from this accounting screen. "
            "Refresh the recoverable task; do not perform another payout."
        )
    (
        handoff,
        cash_completion,
        provider_start,
        provider_completion,
        existing_refund,
        withdrawal,
    ) = await _pos_refund_state_rows(session, refund_request_id=refund_request.id)
    if existing_refund is not None:
        response = _pos_refund_request_read(
            refund_request,
            order=order,
            handoff=handoff,
            cash_completion=cash_completion,
            provider_start=provider_start,
            provider_completion=provider_completion,
            refund=existing_refund,
        )
    else:
        if withdrawal is not None:
            raise BusinessRuleError(
                "This provider task was resolved as not completed and cannot be "
                "finalized. A protected owner must inspect the conflicting evidence."
            )
        if provider_completion is None:
            raise BusinessRuleError(
                "No durable provider-completion fact exists. Record the provider "
                "outcome first; do not perform another payout."
            )
        if tenant.user_id != provider_completion.settled_by and not tenant.protected_access:
            recorder = await session.get(User, provider_completion.settled_by)
            recorder_name = recorder.name if recorder is not None else "another employee"
            raise ForbiddenError(
                f"{recorder_name} recorded this provider completion. They must finish "
                "its accounting, or a protected owner must explicitly take over."
            )
        finalized_at = datetime.now(timezone.utc)
        refund = await _settle_pos_refund(
            session,
            refund_request=refund_request,
            order=order,
            shift=shift,
            # The completion insert is the authoritative server-side money
            # movement time. A delayed recovery must not shift revenue/refunds
            # into a later accounting period merely because finalization retried.
            settled_at=provider_completion.created_at,
            accounting_finalized_at=finalized_at,
            client_occurred_at=provider_completion.provider_settled_at,
            captured_time_reconciled=provider_completion.captured_time_reconciled,
            provider_evidence_reconciled=(provider_completion.provider_evidence_reconciled),
            settled_by=tenant.user_id,
            idempotency_key=idempotency_key,
            external_reference=provider_completion.external_reference,
            provider_settled_at=provider_completion.provider_settled_at,
        )
        await session.flush()
        response = _pos_refund_request_read(
            refund_request,
            order=order,
            handoff=handoff,
            cash_completion=cash_completion,
            provider_start=provider_start,
            provider_completion=provider_completion,
            refund=refund,
        )
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/refund-requests/{refund_request_id}/withdraw-provider",
    response_model=PosRefundRequestRead,
    status_code=status.HTTP_201_CREATED,
)
async def withdraw_pos_provider_refund(
    refund_request_id: UUID,
    payload: PosRefundProviderWithdrawalRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund")),
) -> PosRefundRequestRead:
    if not tenant.protected_access:
        raise ForbiddenError("Only a protected owner may withdraw a provider refund reservation.")
    if not payload.provider_not_completed:
        raise BusinessRuleError(
            "Withdraw only after verifying that no provider payout occurred. If the "
            "provider succeeded, record its reference instead."
        )
    clean_reason = payload.reason.strip()
    if len(clean_reason) < 3:
        raise BusinessRuleError("Explain how the owner verified that no provider refund completed.")
    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return PosRefundRequestRead.model_validate(replay["body"])
    order, shift, refund_request = await _locked_pos_refund_context(
        session,
        refund_request_id=refund_request_id,
        payload_shift_id=payload.shift_id,
        tenant=tenant,
        operation="withdraw this incomplete provider POS refund",
    )
    if refund_request.settlement_method == "cash":
        raise BusinessRuleError("This is a cash refund. Use the cash withdrawal decision instead.")
    if int(refund_request.amount_minor) != payload.expected_amount_minor:
        raise BusinessRuleError(
            "The reserved amount differs from this withdrawal. Refresh the task."
        )
    (
        handoff,
        cash_completion,
        provider_start,
        provider_completion,
        refund,
        withdrawal,
    ) = await _pos_refund_state_rows(session, refund_request_id=refund_request.id)
    if handoff is not None:
        raise BusinessRuleError(
            "This provider refund has inconsistent cash-handover provenance. A "
            "protected owner must review it."
        )
    if refund is not None:
        raise BusinessRuleError(
            "This provider refund is already settled and cannot be withdrawn. "
            "No second financial movement was made."
        )
    if provider_completion is not None:
        raise BusinessRuleError(
            "Provider completion is already recorded. This task cannot be withdrawn; "
            "finish its accounting and do not perform another payout."
        )
    if provider_start is not None and withdrawal is None:
        raise BusinessRuleError(
            "Provider payout is already in progress. It cannot be simply withdrawn "
            "while an external transaction may be completing. A protected owner must "
            "verify the provider record and use Resolve provider payout. Do not start "
            "a second payout."
        )
    if withdrawal is None:
        withdrawn_at = _validated_pos_financial_time(
            request=request,
            occurred_at=payload.withdrawn_at,
            shift=shift,
            now=datetime.now(timezone.utc),
            action_name="POS provider refund withdrawal",
        )
        if withdrawn_at < refund_request.accepted_at:
            raise BusinessRuleError(
                "The withdrawal time predates this accepted provider refund. Refresh "
                "the task and verify the provider record again; nothing was changed."
            )
        withdrawal = PosRefundWithdrawal(
            id=uuid4(),
            company_id=tenant.company_id,
            refund_request_id=refund_request.id,
            branch_id=shift.branch_id,
            terminal_id=shift.terminal_id,
            shift_id=shift.id,
            resolution="provider_not_started",
            reason=clean_reason,
            withdrawn_at=withdrawn_at,
            withdrawn_by=tenant.user_id,
            idempotency_key=idempotency_key,
        )
        session.add(withdrawal)
        await session.flush()
    response = _pos_refund_request_read(
        refund_request,
        order=order,
        cash_completion=cash_completion,
        provider_start=provider_start,
        provider_completion=provider_completion,
        withdrawal=withdrawal,
    )
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/refund-requests/{refund_request_id}/resolve-provider-payout",
    response_model=PosRefundRequestRead,
    status_code=status.HTTP_201_CREATED,
)
async def resolve_pos_provider_refund_payout(
    refund_request_id: UUID,
    payload: PosRefundProviderPayoutResolutionRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund.reconcile")),
) -> PosRefundRequestRead:
    """Authorised reconciliation after durable proof that no provider payout completed."""
    await require_permission(session, tenant, "pos.refund.reconcile")
    if not payload.provider_not_completed:
        raise BusinessRuleError(
            "Resolve a started provider payout only after checking the provider "
            "dashboard and confirming that no refund completed."
        )
    verification_reference = payload.verification_reference.strip()
    if len(verification_reference) < 3:
        raise BusinessRuleError(
            "Enter the provider search, case, reversal, or transaction reference used "
            "to verify that no payout completed."
        )
    clean_reason = payload.reason.strip()
    if len(clean_reason) < 3:
        raise BusinessRuleError(
            "Explain how the provider was checked and why the payout was abandoned."
        )
    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return PosRefundRequestRead.model_validate(replay["body"])
    order, shift, refund_request = await _locked_pos_refund_context(
        session,
        refund_request_id=refund_request_id,
        payload_shift_id=payload.shift_id,
        tenant=tenant,
        operation="resolve this started provider POS refund payout",
        # This transition records verified proof that no provider payout
        # happened; it does not move money.  The dedicated high-trust
        # pos.refund.reconcile permission is therefore the authority, even
        # when another employee opened the same exact shift.
        require_shift_actor=False,
    )
    if refund_request.settlement_method == "cash":
        raise BusinessRuleError("This is not a provider refund payout.")
    if int(refund_request.amount_minor) != payload.expected_amount_minor:
        raise BusinessRuleError(
            "The reserved amount differs from this resolution. Refresh the task."
        )
    (
        handoff,
        cash_completion,
        provider_start,
        provider_completion,
        refund,
        withdrawal,
    ) = await _pos_refund_state_rows(session, refund_request_id=refund_request.id)
    if handoff is not None:
        raise BusinessRuleError(
            "This provider refund has inconsistent cash-handover provenance. A "
            "protected owner must review it."
        )
    if provider_start is None:
        raise BusinessRuleError("No provider payout was started. Use Withdraw reservation instead.")
    if refund is not None:
        raise BusinessRuleError(
            "This provider refund is already settled and cannot be resolved as failed."
        )
    if provider_completion is not None:
        raise BusinessRuleError(
            "Provider completion is already recorded. It cannot be resolved as an "
            "abandoned payout; finish its accounting and do not start another payout."
        )
    if withdrawal is None:
        server_now = datetime.now(timezone.utc)
        if payload.provider_checked_at.tzinfo is None:
            raise BusinessRuleError("Provider verification time must include a timezone.")
        provider_checked_at = payload.provider_checked_at.astimezone(timezone.utc)
        if provider_checked_at > server_now + timedelta(minutes=5):
            raise BusinessRuleError(
                "Provider verification time is ahead of the server. Correct the "
                "device time and verify the provider record again."
            )
        if provider_checked_at < provider_start.started_at:
            raise BusinessRuleError(
                "Provider verification must be performed after the payout was started."
            )
        withdrawal = PosRefundWithdrawal(
            id=uuid4(),
            company_id=tenant.company_id,
            refund_request_id=refund_request.id,
            branch_id=shift.branch_id,
            terminal_id=shift.terminal_id,
            shift_id=shift.id,
            resolution="provider_payout_abandoned",
            reason=clean_reason,
            verification_reference=verification_reference,
            verification_status=payload.provider_status,
            verified_at=provider_checked_at,
            withdrawn_at=server_now,
            withdrawn_by=tenant.user_id,
            idempotency_key=idempotency_key,
        )
        session.add(withdrawal)
        await session.flush()
    response = _pos_refund_request_read(
        refund_request,
        order=order,
        cash_completion=cash_completion,
        provider_start=provider_start,
        provider_completion=provider_completion,
        withdrawal=withdrawal,
    )
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


def _pos_refund_evidence_reconciliation_read(
    row: PosRefundEvidenceReconciliation,
    *,
    actor_name: str | None,
) -> PosRefundEvidenceReconciliationRead:
    return PosRefundEvidenceReconciliationRead(
        id=row.id,
        refund_id=row.refund_id,
        evidence_kind=row.evidence_kind,
        proof_reference=row.proof_reference,
        reason=row.reason,
        reconciled_at=row.reconciled_at,
        reconciled_by=row.reconciled_by,
        reconciled_by_name=actor_name,
    )


def _pos_refund_evidence_scope(tenant: TenantContext) -> tuple:
    """Keep operational evidence review inside the actor's authenticated shop.

    The protected audit owner may review the company-wide immutable register.
    Ordinary owners receive ``pos.refund.reconcile`` through a branch-scoped
    role, so the permission must not become a cross-branch data or mutation
    capability merely because every branch belongs to the same company.
    """
    conditions = [Refund.company_id == tenant.company_id]
    if not tenant.audit_access:
        # branch_id is normally populated by authentication. Comparing the
        # non-null Refund column with None deliberately fails closed for a
        # malformed/legacy branchless operational token.
        conditions.append(Refund.branch_id == tenant.branch_id)
    return tuple(conditions)


@router.get(
    "/refund-evidence-reconciliations/pending",
    response_model=list[PendingPosRefundEvidenceRead],
)
async def list_pending_pos_refund_evidence(
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.refund.reconcile")),
    limit: int = Query(default=100, ge=1, le=200),
) -> list[PendingPosRefundEvidenceRead]:
    """List weak provider/time evidence that still needs owner verification."""
    await require_permission(session, tenant, "pos.refund.reconcile")

    async def _pending_rows(kind: str, flag_column):
        already_resolved = (
            select(PosRefundEvidenceReconciliation.id)
            .where(
                PosRefundEvidenceReconciliation.refund_id == Refund.id,
                PosRefundEvidenceReconciliation.evidence_kind == kind,
            )
            .exists()
        )
        return (
            (
                await session.execute(
                    select(Refund)
                    .where(
                        *_pos_refund_evidence_scope(tenant),
                        Refund.request_id.is_not(None),
                        flag_column.is_(False),
                        ~already_resolved,
                    )
                    .order_by(Refund.settled_at, Refund.id)
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )

    provider_rows = await _pending_rows("provider_reference", Refund.provider_evidence_reconciled)
    time_rows = await _pending_rows("captured_time", Refund.captured_time_reconciled)
    pending = [
        PendingPosRefundEvidenceRead(
            refund_id=row.id,
            request_id=row.request_id,
            order_id=row.order_id,
            evidence_kind="provider_reference",
            amount_minor=int(row.amount_minor),
            settlement_method=str(row.settlement_method),
            settled_at=row.settled_at or row.created_at,
            external_reference=row.external_reference,
            client_occurred_at=row.client_occurred_at,
        )
        for row in provider_rows
    ] + [
        PendingPosRefundEvidenceRead(
            refund_id=row.id,
            request_id=row.request_id,
            order_id=row.order_id,
            evidence_kind="captured_time",
            amount_minor=int(row.amount_minor),
            settlement_method=str(row.settlement_method),
            settled_at=row.settled_at or row.created_at,
            external_reference=row.external_reference,
            client_occurred_at=row.client_occurred_at,
        )
        for row in time_rows
    ]
    return sorted(pending, key=lambda row: (row.settled_at, row.evidence_kind))[:limit]


@router.get(
    "/refund-evidence-reconciliations",
    response_model=list[PosRefundEvidenceReconciliationRead],
)
async def list_pos_refund_evidence_reconciliations(
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.refund.reconcile")),
    limit: int = Query(default=100, ge=1, le=200),
) -> list[PosRefundEvidenceReconciliationRead]:
    """Return the append-only owner evidence-review register."""
    await require_permission(session, tenant, "pos.refund.reconcile")
    rows = (
        await session.execute(
            select(PosRefundEvidenceReconciliation, User.name)
            .join(Refund, Refund.id == PosRefundEvidenceReconciliation.refund_id)
            .join(User, User.id == PosRefundEvidenceReconciliation.reconciled_by)
            .where(
                PosRefundEvidenceReconciliation.company_id == tenant.company_id,
                *_pos_refund_evidence_scope(tenant),
            )
            .order_by(
                PosRefundEvidenceReconciliation.reconciled_at.desc(),
                PosRefundEvidenceReconciliation.id.desc(),
            )
            .limit(limit)
        )
    ).all()
    return [
        _pos_refund_evidence_reconciliation_read(row, actor_name=actor_name)
        for row, actor_name in rows
    ]


@router.post(
    "/refund-evidence-reconciliations",
    response_model=PosRefundEvidenceReconciliationRead,
    status_code=status.HTTP_201_CREATED,
)
async def reconcile_pos_refund_evidence(
    payload: PosRefundEvidenceReconciliationCreate,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.refund.reconcile")),
) -> PosRefundEvidenceReconciliationRead:
    """Append owner proof without rewriting the original Refund evidence."""
    await require_permission(session, tenant, "pos.refund.reconcile")
    clean_proof = payload.proof_reference.strip()
    clean_reason = payload.reason.strip()
    if len(clean_proof) < 3:
        raise BusinessRuleError(
            "Enter the provider, CCTV, receipt, or case reference used for review."
        )
    if len(clean_reason) < 3:
        raise BusinessRuleError("Explain how the refund evidence was verified.")

    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return PosRefundEvidenceReconciliationRead.model_validate(replay["body"])

    refund = (
        await session.execute(
            select(Refund)
            .where(
                Refund.id == payload.refund_id,
                *_pos_refund_evidence_scope(tenant),
                Refund.request_id.is_not(None),
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if refund is None:
        raise NotFoundError("POS refund settlement not found")
    flag = (
        refund.provider_evidence_reconciled
        if payload.evidence_kind == "provider_reference"
        else refund.captured_time_reconciled
    )
    if flag is not False:
        raise BusinessRuleError(
            "This evidence was not flagged for reconciliation. The immutable refund "
            "record was not changed."
        )

    existing = (
        await session.execute(
            select(PosRefundEvidenceReconciliation)
            .where(
                PosRefundEvidenceReconciliation.refund_id == refund.id,
                PosRefundEvidenceReconciliation.evidence_kind == payload.evidence_kind,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if existing is not None:
        if existing.proof_reference != clean_proof or existing.reason != clean_reason:
            raise BusinessRuleError(
                "This refund evidence was already reconciled with different proof. "
                "Open the immutable review register; do not overwrite it."
            )
        original_actor = await session.get(User, existing.reconciled_by)
        response = _pos_refund_evidence_reconciliation_read(
            existing,
            actor_name=original_actor.name if original_actor is not None else None,
        )
    else:
        row = PosRefundEvidenceReconciliation(
            id=uuid4(),
            company_id=tenant.company_id,
            refund_id=refund.id,
            evidence_kind=payload.evidence_kind,
            proof_reference=clean_proof,
            reason=clean_reason,
            reconciled_at=datetime.now(timezone.utc),
            reconciled_by=tenant.user_id,
            idempotency_key=idempotency_key,
        )
        session.add(row)
        await session.flush()
        current_actor = await session.get(User, tenant.user_id)
        response = _pos_refund_evidence_reconciliation_read(
            row,
            actor_name=current_actor.name if current_actor is not None else None,
        )
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


async def _normalized_customer_spend(
    session,
    *,
    company_id: UUID,
    customer_id: UUID,
) -> tuple[int, int, int, int, int]:
    """Return authoritative gross/refund components and net customer spend."""
    pos_gross = int(
        (
            await session.execute(
                select(func.coalesce(func.sum(Order.total_minor), 0)).where(
                    Order.company_id == company_id,
                    Order.customer_id == customer_id,
                    Order.status.in_(("paid", "refunded")),
                )
            )
        ).scalar_one()
        or 0
    )
    pos_refunds = int(
        (
            await session.execute(
                select(func.coalesce(func.sum(Refund.amount_minor), 0))
                .join(Order, Order.id == Refund.order_id)
                .where(
                    Order.company_id == company_id,
                    Order.customer_id == customer_id,
                )
            )
        ).scalar_one()
        or 0
    )
    membership_gross = int(
        (
            await session.execute(
                select(func.coalesce(func.sum(MembershipPayment.amount_minor), 0))
                .join(
                    CustomerMembership,
                    CustomerMembership.id == MembershipPayment.membership_id,
                )
                .where(
                    MembershipPayment.company_id == company_id,
                    CustomerMembership.customer_id == customer_id,
                )
            )
        ).scalar_one()
        or 0
    )
    membership_refunds = int(
        (
            await session.execute(
                select(func.coalesce(func.sum(MembershipRefundSettlement.amount_minor), 0))
                .join(
                    MembershipPayment,
                    MembershipPayment.id == MembershipRefundSettlement.payment_id,
                )
                .join(
                    CustomerMembership,
                    CustomerMembership.id == MembershipPayment.membership_id,
                )
                .where(
                    MembershipRefundSettlement.company_id == company_id,
                    CustomerMembership.customer_id == customer_id,
                )
            )
        ).scalar_one()
        or 0
    )
    net = pos_gross + membership_gross - pos_refunds - membership_refunds
    return pos_gross, membership_gross, pos_refunds, membership_refunds, net


def _customer_spend_reconciliation_read(
    row: CustomerSpendReconciliation,
    *,
    customer_name: str | None,
) -> CustomerSpendReconciliationRead:
    return CustomerSpendReconciliationRead(
        id=row.id,
        customer_id=row.customer_id,
        customer_name=customer_name,
        pos_refund_id=row.pos_refund_id,
        membership_refund_settlement_id=row.membership_refund_settlement_id,
        source_reconciliation_state=row.source_reconciliation_state,
        source_amount_minor=int(row.source_amount_minor),
        before_total_spent_minor=int(row.before_total_spent_minor),
        after_total_spent_minor=int(row.after_total_spent_minor),
        adjustment_minor=int(row.adjustment_minor),
        pos_gross_minor=int(row.pos_gross_minor),
        membership_gross_minor=int(row.membership_gross_minor),
        pos_refunds_minor=int(row.pos_refunds_minor),
        membership_refunds_minor=int(row.membership_refunds_minor),
        reason=row.reason,
        reconciled_at=row.reconciled_at,
        reconciled_by=row.reconciled_by,
    )


@router.get(
    "/customer-spend-reconciliations/pending",
    response_model=list[PendingCustomerSpendReconciliationRead],
)
async def list_pending_customer_spend_reconciliations(
    session: SessionDep,
    tenant: TenantContext = Depends(requires("admin.system")),
    limit: int = Query(default=100, ge=1, le=200),
) -> list[PendingCustomerSpendReconciliationRead]:
    """List known underflows and explicit unknown legacy POS LTV outcomes."""
    if not tenant.protected_access:
        raise ForbiddenError(
            "Only a protected owner can review customer-spend reconciliation tasks."
        )
    pos_rows = (
        await session.execute(
            select(Refund, Order, Customer)
            .join(Order, Order.id == Refund.order_id)
            .join(Customer, Customer.id == Order.customer_id)
            .outerjoin(
                CustomerSpendReconciliation,
                CustomerSpendReconciliation.pos_refund_id == Refund.id,
            )
            .where(
                Order.company_id == tenant.company_id,
                Refund.customer_spend_reconciled.is_not(True),
                CustomerSpendReconciliation.id.is_(None),
            )
            .limit(limit)
        )
    ).all()
    membership_rows = (
        await session.execute(
            select(MembershipRefundSettlement, Customer)
            .join(
                MembershipPayment,
                MembershipPayment.id == MembershipRefundSettlement.payment_id,
            )
            .join(
                CustomerMembership,
                CustomerMembership.id == MembershipPayment.membership_id,
            )
            .join(Customer, Customer.id == CustomerMembership.customer_id)
            .outerjoin(
                CustomerSpendReconciliation,
                CustomerSpendReconciliation.membership_refund_settlement_id
                == MembershipRefundSettlement.id,
            )
            .where(
                MembershipRefundSettlement.company_id == tenant.company_id,
                MembershipRefundSettlement.customer_spend_reconciled.is_(False),
                CustomerSpendReconciliation.id.is_(None),
            )
            .limit(limit)
        )
    ).all()
    pending = [
        PendingCustomerSpendReconciliationRead(
            source_type="pos_refund",
            source_id=refund.id,
            order_id=order.id,
            customer_id=customer.id,
            customer_name=customer.name,
            current_total_spent_minor=int(customer.total_spent_minor or 0),
            amount_minor=int(refund.amount_minor),
            settled_at=refund.settled_at or refund.created_at,
            reconciliation_state=(
                "legacy_unknown" if refund.customer_spend_reconciled is None else "unreconciled"
            ),
            refund_reason_code=refund.reason_code,
        )
        for refund, order, customer in pos_rows
    ] + [
        PendingCustomerSpendReconciliationRead(
            source_type="membership_refund",
            source_id=settlement.id,
            customer_id=customer.id,
            customer_name=customer.name,
            current_total_spent_minor=int(customer.total_spent_minor or 0),
            amount_minor=int(settlement.amount_minor),
            settled_at=settlement.settled_at,
            reconciliation_state="unreconciled",
        )
        for settlement, customer in membership_rows
    ]
    return sorted(pending, key=lambda row: row.settled_at)[:limit]


@router.post(
    "/customer-spend-reconciliations",
    response_model=CustomerSpendReconciliationRead,
    status_code=status.HTTP_201_CREATED,
)
async def reconcile_customer_spend(
    payload: CustomerSpendReconciliationCreate,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("admin.system")),
) -> CustomerSpendReconciliationRead:
    """Append an owner-approved LTV repair without rewriting financial facts."""
    if not tenant.protected_access:
        raise ForbiddenError("Only a protected owner can reconcile customer lifetime spend.")
    if (payload.pos_refund_id is None) == (payload.membership_refund_settlement_id is None):
        raise BusinessRuleError("Choose exactly one pending POS or membership refund settlement.")
    clean_reason = payload.reason.strip()
    if len(clean_reason) < 3:
        raise BusinessRuleError("Explain why this customer-spend repair is required.")

    idempotency_key, request_hash = _require_idempotency(request)
    replay = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if replay:
        return CustomerSpendReconciliationRead.model_validate(replay["body"])

    customer = (
        await session.execute(
            select(Customer)
            .where(
                Customer.id == payload.customer_id,
                Customer.company_id == tenant.company_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if customer is None:
        raise NotFoundError("Customer not found")
    before_total = int(customer.total_spent_minor or 0)
    if before_total < 0:
        raise BusinessRuleError(
            "Customer lifetime spend is negative. Repair the source attribution before "
            "applying a reconciliation."
        )
    if before_total != payload.expected_current_total_spent_minor:
        raise BusinessRuleError(
            "Customer lifetime spend changed. Refresh the reconciliation task before "
            "applying a correction."
        )

    source_order: Order | None = None
    if payload.pos_refund_id is not None:
        pos_source = (
            await session.execute(
                select(Refund, Order)
                .join(Order, Order.id == Refund.order_id)
                .where(
                    Refund.id == payload.pos_refund_id,
                    Order.company_id == tenant.company_id,
                    Order.customer_id == customer.id,
                    or_(
                        Refund.company_id.is_(None),
                        Refund.company_id == tenant.company_id,
                    ),
                )
            )
        ).one_or_none()
        source_row, source_order = pos_source if pos_source is not None else (None, None)
        source_type = "pos"
    else:
        source_row = (
            await session.execute(
                select(MembershipRefundSettlement)
                .join(
                    MembershipPayment,
                    MembershipPayment.id == MembershipRefundSettlement.payment_id,
                )
                .join(
                    CustomerMembership,
                    CustomerMembership.id == MembershipPayment.membership_id,
                )
                .where(
                    MembershipRefundSettlement.id == payload.membership_refund_settlement_id,
                    MembershipRefundSettlement.company_id == tenant.company_id,
                    CustomerMembership.customer_id == customer.id,
                )
            )
        ).scalar_one_or_none()
        source_type = "membership"
    if source_row is None:
        raise NotFoundError("Pending customer-spend reconciliation source not found")
    if source_row.customer_spend_reconciled is True:
        raise BusinessRuleError("This settlement is not marked for customer-spend reconciliation.")
    source_reconciliation_state = (
        "legacy_unknown"
        if source_type == "pos" and source_row.customer_spend_reconciled is None
        else "unreconciled"
    )
    if source_type == "membership" and source_row.customer_spend_reconciled is not False:
        raise BusinessRuleError(
            "This membership settlement is not marked for customer-spend reconciliation."
        )

    if source_type == "pos":
        if source_order is None:
            raise NotFoundError("Pending POS customer-spend source order not found")
        source_approver_company = (
            await session.execute(select(User.company_id).where(User.id == source_row.approved_by))
        ).scalar_one_or_none()
        paid_total = await _paid_total(session, source_order.id)
        refunded_total = await _refunded_total(session, source_order.id)
        if (
            source_order.status not in {"paid", "refunded"}
            or source_approver_company != tenant.company_id
            or int(source_row.amount_minor or 0) <= 0
            or paid_total <= 0
            or paid_total != int(source_order.total_minor or 0)
            or int(source_row.amount_minor) > paid_total
            or refunded_total > paid_total
        ):
            raise BusinessRuleError(
                "This historical refund cannot be normalized safely because its "
                "company, approver, paid amount, or cumulative refunded amount is "
                "inconsistent. Repair the source attribution before changing lifetime "
                "spend."
            )

    prior_fact_stmt = select(CustomerSpendReconciliation.id).where(
        CustomerSpendReconciliation.company_id == tenant.company_id
    )
    if source_type == "pos":
        prior_fact_stmt = prior_fact_stmt.where(
            CustomerSpendReconciliation.pos_refund_id == source_row.id
        )
    else:
        prior_fact_stmt = prior_fact_stmt.where(
            CustomerSpendReconciliation.membership_refund_settlement_id == source_row.id
        )
    if (await session.execute(prior_fact_stmt)).scalar_one_or_none() is not None:
        raise BusinessRuleError("This customer-spend task was already reconciled.")

    # A phone-only historical order may belong to this customer but cannot be
    # attributed safely. Refuse to manufacture a deterministic-looking LTV
    # until an owner explicitly repairs the normalized customer link.
    if customer.phone:
        possible_legacy_orders = int(
            (
                await session.execute(
                    select(func.count(Order.id)).where(
                        Order.company_id == tenant.company_id,
                        Order.customer_id.is_(None),
                        Order.customer_phone == customer.phone,
                        Order.status.in_(("paid", "refunded")),
                    )
                )
            ).scalar_one()
            or 0
        )
        if possible_legacy_orders:
            raise BusinessRuleError(
                f"{possible_legacy_orders} historical paid order(s) match this phone "
                "but have no verified customer link. Repair those links before "
                "reconciling lifetime spend."
            )

    (
        pos_gross,
        membership_gross,
        pos_refunds,
        membership_refunds,
        after_total,
    ) = await _normalized_customer_spend(
        session,
        company_id=tenant.company_id,
        customer_id=customer.id,
    )
    if after_total < 0:
        raise BusinessRuleError(
            "Normalized refunds exceed verified customer collections. Repair the "
            "source attribution before changing lifetime spend."
        )

    now = datetime.now(timezone.utc)
    reconciliation = CustomerSpendReconciliation(
        id=uuid4(),
        company_id=tenant.company_id,
        customer_id=customer.id,
        pos_refund_id=(source_row.id if source_type == "pos" else None),
        membership_refund_settlement_id=(source_row.id if source_type == "membership" else None),
        source_reconciliation_state=source_reconciliation_state,
        source_amount_minor=int(source_row.amount_minor),
        before_total_spent_minor=before_total,
        after_total_spent_minor=after_total,
        adjustment_minor=after_total - before_total,
        pos_gross_minor=pos_gross,
        membership_gross_minor=membership_gross,
        pos_refunds_minor=pos_refunds,
        membership_refunds_minor=membership_refunds,
        reason=clean_reason,
        reconciled_at=now,
        reconciled_by=tenant.user_id,
        idempotency_key=idempotency_key,
    )
    session.add(reconciliation)
    await session.flush()
    customer.total_spent_minor = after_total
    await session.flush()
    response = _customer_spend_reconciliation_read(
        reconciliation,
        customer_name=customer.name,
    )
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_201_CREATED,
        body=response.model_dump(mode="json"),
    )
    return response


@router.get("/refund-requests", response_model=list[PosRefundRequestRead])
async def list_pos_refund_requests(
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.refund")),
    unresolved: bool = True,
    shift_id: UUID | None = None,
    client_action_id: str | None = None,
    limit: int = Query(default=100, ge=1, le=200),
) -> list[PosRefundRequestRead]:
    return await _pos_refund_request_reads(
        session, tenant=tenant, unresolved=unresolved, shift_id=shift_id,
        client_action_id=client_action_id, limit=limit,
    )


@router.get("/refund-requests/{refund_request_id}", response_model=PosRefundRequestRead)
async def get_pos_refund_request(
    refund_request_id: UUID,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.refund")),
) -> PosRefundRequestRead:
    rows = await _pos_refund_request_reads(
        session, tenant=tenant, unresolved=False, refund_request_id=refund_request_id, limit=1,
    )
    if not rows:
        raise NotFoundError("POS refund request not found in this branch and terminal")
    return rows[0]


async def _pos_refund_request_reads(
    session, *, tenant: TenantContext, unresolved: bool = True,
    shift_id: UUID | None = None, client_action_id: str | None = None,
    limit: int = 100, refund_request_id: UUID | None = None,
) -> list[PosRefundRequestRead]:
    if tenant.terminal_id is None or tenant.branch_id is None:
        raise BusinessRuleError("Select this tablet's branch and terminal first.")
    stmt = (
        select(
            PosRefundRequest,
            Order,
            PosRefundCashHandoff,
            PosRefundCashHandoffCompletion,
            PosRefundProviderPayoutStart,
            PosRefundProviderSettlement,
            Refund,
            PosRefundWithdrawal,
        )
        .join(Order, Order.id == PosRefundRequest.order_id)
        .outerjoin(
            PosRefundCashHandoff,
            PosRefundCashHandoff.refund_request_id == PosRefundRequest.id,
        )
        .outerjoin(
            PosRefundCashHandoffCompletion,
            PosRefundCashHandoffCompletion.refund_request_id == PosRefundRequest.id,
        )
        .outerjoin(
            PosRefundProviderPayoutStart,
            PosRefundProviderPayoutStart.refund_request_id == PosRefundRequest.id,
        )
        .outerjoin(
            PosRefundProviderSettlement,
            PosRefundProviderSettlement.refund_request_id == PosRefundRequest.id,
        )
        .outerjoin(Refund, Refund.request_id == PosRefundRequest.id)
        .outerjoin(
            PosRefundWithdrawal,
            PosRefundWithdrawal.refund_request_id == PosRefundRequest.id,
        )
        .where(
            Order.company_id == tenant.company_id,
            Order.branch_id == tenant.branch_id,
            Order.terminal_id == tenant.terminal_id,
            PosRefundRequest.company_id == tenant.company_id,
            PosRefundRequest.branch_id == tenant.branch_id,
            PosRefundRequest.terminal_id == tenant.terminal_id,
        )
        .order_by(PosRefundRequest.accepted_at.desc())
        .limit(limit)
    )
    if refund_request_id is not None:
        stmt = stmt.where(PosRefundRequest.id == refund_request_id)
    if unresolved:
        stmt = stmt.where(Refund.id.is_(None), PosRefundWithdrawal.id.is_(None))
    if shift_id is not None:
        stmt = stmt.where(PosRefundRequest.shift_id == shift_id)
    if client_action_id:
        stmt = stmt.where(PosRefundRequest.client_action_id == client_action_id.strip())
    rows = (await session.execute(stmt)).all()
    actor_ids = {
        actor_id
        for (
            refund_request,
            _order,
            handoff,
            cash_completion,
            provider_start,
            provider_completion,
            refund,
            withdrawal,
        ) in rows
        for actor_id in (
            refund_request.approved_by,
            handoff.started_by if handoff else None,
            cash_completion.recorded_by if cash_completion else None,
            provider_start.started_by if provider_start else None,
            provider_completion.settled_by if provider_completion else None,
            refund.settled_by if refund else None,
            withdrawal.withdrawn_by if withdrawal else None,
        )
        if actor_id is not None
    }
    actor_names = {
        user_id: name
        for user_id, name in (
            await session.execute(
                select(User.id, User.name).where(
                    User.company_id == tenant.company_id,
                    User.id.in_(actor_ids),
                )
            )
        ).all()
    }
    return [
        _pos_refund_request_read(
            refund_request,
            order=order,
            handoff=handoff,
            cash_completion=cash_completion,
            provider_start=provider_start,
            provider_completion=provider_completion,
            refund=refund,
            withdrawal=withdrawal,
            actor_names=actor_names,
        )
        for (
            refund_request,
            order,
            handoff,
            cash_completion,
            provider_start,
            provider_completion,
            refund,
            withdrawal,
        ) in rows
    ]


@router.post("/shifts/open", status_code=status.HTTP_201_CREATED)
async def open_shift(
    payload: ShiftOpenRequest,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.shift.open")),
    request: Request = None,
) -> dict:
    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required to open a shift")
    if tenant.branch_id is None:
        raise BusinessRuleError("token has no branch_id")
    # Share the exact-key retirement fence with atomic Start work; legacy
    # captures retain their original endpoint/body/time semantics.
    opening_key = getattr(request.state, "idempotency_key", None) if request else None
    if opening_key:
        await session.execute(text("SELECT dcompany_start_work_lock(:key)"), {"key": opening_key})
        if await session.scalar(text("SELECT 1 FROM shift_start_work_cancellations WHERE action_key=:key"), {"key": opening_key}):
            raise ConflictError("This exact saved shift start was cancelled by an Owner. Review its retained resolution.")
    # Terminal management locks branch -> terminal. Use the same order here so
    # an archive/configuration change cannot pass its no-open-shift check while
    # this request is creating a shift on the same workspace.
    branch = (
        await session.execute(
            select(Branch)
            .where(
                Branch.id == tenant.branch_id,
                Branch.company_id == tenant.company_id,
                Branch.deleted_at.is_(None),
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if branch is None:
        raise BusinessRuleError(
            "This shop is no longer available. Reload the app before opening a shift."
        )
    terminal = (
        await session.execute(
            select(Terminal)
            .where(
                Terminal.id == tenant.terminal_id,
                Terminal.branch_id == tenant.branch_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if terminal is None:
        raise BusinessRuleError(
            "The selected workspace does not belong to this shop. Reload the app "
            "and use its active workspace before opening a shift."
        )
    if not terminal.is_active:
        raise BusinessRuleError(
            "This workspace has been archived and cannot open a shift. Reload the "
            "app and use the active workspace."
        )
    if terminal.purpose != "hybrid":
        raise BusinessRuleError(
            "This Gaming Centre requires one Hybrid workspace for Gaming, POS and "
            "Shift. Ask the owner to complete the one-workspace setup before "
            "opening a shift."
        )

    capture = read_opening_capture(request, datetime.now(timezone.utc))
    opening_client_platform = _shift_opening_client_platform(
        request,
        opening_action_id=capture.key,
        was_offline=capture.offline,
    )
    opening_client_installation_id = _shift_opening_installation_id(
        request,
        platform=opening_client_platform,
    )
    if capture.key:
        # The permanent cleanup fence must run before an ordinary shift lookup.
        # Otherwise a delayed replay could return a shift recreated with the
        # retired opening key and bypass the durable cleanup receipt.
        await refuse_retired_action_replay(
            session,
            action_key=capture.key,
            request_hash=capture.request_hash,
            user_id=tenant.user_id,
            terminal_id=tenant.terminal_id,
        )
        # Later cleanups delete shifts whose opening key lives only on the
        # shift row, so no retained idempotency receipt can absorb a replay.
        await refuse_versioned_shift_opening_replay(
            session,
            company_id=tenant.company_id,
            action_key=capture.key,
            request_hash=capture.request_hash,
            user_id=tenant.user_id,
            terminal_id=tenant.terminal_id,
        )
        receipt = (
            await session.execute(
                select(Shift)
                .where(
                    Shift.company_id == tenant.company_id,
                    Shift.opening_action_id == capture.key,
                )
                .with_for_update()
            )
        ).scalar_one_or_none()
        if receipt is not None:
            if (
                receipt.opening_request_hash != capture.request_hash
                or receipt.opened_by != tenant.user_id
                or receipt.terminal_id != tenant.terminal_id
                or receipt.branch_id != tenant.branch_id
                or receipt.opening_protocol_revision != _SHIFT_OPENING_PROTOCOL_REVISION
                or receipt.opening_client_platform != opening_client_platform
                # A Code21 request may have committed immediately before
                # the app upgraded to Code24. Its exact retained key may
                # replay with a newly available installation UUID; accept
                # the receipt without mutating its immutable NULL marker.
                or (
                    receipt.opening_client_installation_id is not None
                    and receipt.opening_client_installation_id != opening_client_installation_id
                )
            ):
                raise ConflictError(
                    "This saved shift identity was already used with different cash, time, employee or workspace. Nothing changed; review the original saved action."
                )
            if receipt.status != "open":
                raise ConflictError(
                    "This saved shift has already been closed. Ask an owner to reconcile any saved dependent sessions or bills; do not open another shift for this action.",
                    details={"issue": "saved_shift_already_closed", "shift_id": str(receipt.id)},
                )
            return {"id": str(receipt.id), "status": "open"}
    capture.require_fresh()

    # The locked active terminal serializes simultaneous opens. Lock the
    # matching shift row as well: if a close is already updating it, PostgreSQL
    # waits and then re-evaluates status against the committed row instead of
    # returning a shift that became closed during this request.
    existing = (
        await session.execute(
            select(Shift)
            .where(
                Shift.company_id == tenant.company_id,
                Shift.terminal_id == tenant.terminal_id,
                Shift.status == "open",
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if existing:
        if capture.offline:
            raise await _shift_feedback_error(
                session,
                existing,
                issue="saved_shift_conflicts_with_open_shift",
                message="A different shift was opened while this tablet was offline.",
                next_action="Keep the saved shift and its sessions for owner reconciliation. Do not move saved cash or sessions automatically into another shift.",
                known_branch=branch,
                known_terminal=terminal,
            )
        if existing.opened_by != tenant.user_id:
            raise await _shift_feedback_error(
                session,
                existing,
                issue="shift_already_open_by_another_staff",
                message="A shift is already open for this workspace.",
                next_action=(
                    "Use the existing shift. Any staff member with Shift close access "
                    "can close it after all orders, gaming sessions and pending "
                    "payments are resolved."
                ),
                known_branch=branch,
                known_terminal=terminal,
            )
        if int(existing.opening_float_minor or 0) != payload.opening_float_minor:
            raise await _shift_feedback_error(
                session,
                existing,
                issue="shift_already_open_with_different_float",
                message="This shift is already open with a different opening cash amount.",
                next_action=(
                    "Use the existing shift and its recorded opening cash amount; do not "
                    "open a second shift or replace its accountable starting balance."
                ),
                known_branch=branch,
                known_terminal=terminal,
            )
        return {"id": str(existing.id), "status": existing.status}
    if capture.offline:
        previous = (
            await session.execute(
                select(Shift)
                .where(
                    Shift.company_id == tenant.company_id,
                    Shift.terminal_id == tenant.terminal_id,
                    Shift.closed_at.is_not(None),
                    Shift.closed_at > capture.opened_at,
                )
                .order_by(Shift.closed_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if previous is not None:
            raise await _shift_feedback_error(
                session,
                previous,
                issue="saved_shift_overlaps_closed_shift",
                message="The saved opening time overlaps an already closed shift.",
                next_action="Ask an owner to reconcile the saved shift, sessions and cash. Nothing was discarded or moved to another shift.",
                known_branch=branch,
                known_terminal=terminal,
            )
    shift = Shift(
        id=uuid4(),
        company_id=tenant.company_id,
        branch_id=tenant.branch_id,
        terminal_id=tenant.terminal_id,
        opened_by=tenant.user_id,
        opened_at=capture.opened_at,
        opening_action_id=capture.key,
        opening_request_hash=capture.request_hash,
        opening_received_at=capture.received_at,
        opening_was_offline=capture.offline,
        opening_protocol_revision=_SHIFT_OPENING_PROTOCOL_REVISION,
        opening_client_platform=opening_client_platform,
        opening_client_installation_id=opening_client_installation_id,
        opening_float_minor=payload.opening_float_minor,
        expected_minor=payload.opening_float_minor,
        status="open",
    )
    session.add(shift)
    record_operation(
        session, company_id=tenant.company_id, actor_user_id=tenant.user_id,
        terminal_id=tenant.terminal_id, action="shift_opened", entity_type="Shift",
        entity_id=shift.id, operation_id=capture.key,
        after={"opening_float_minor": payload.opening_float_minor,
               "branch_id": str(tenant.branch_id), "status": "open",
               "opened_at": capture.opened_at.isoformat()},
    )
    return {"id": str(shift.id), "status": "open"}


async def _close_shift_impl(
    shift_id: UUID,
    payload: ShiftCloseRequest,
    session: SessionDep,
    tenant: TenantContext,
    request: Request | None,
    *,
    recovery: ShiftRecoveryCloseRequest | None = None,
) -> dict:
    # Do not let a guessed foreign-tenant UUID acquire even a transient row
    # lock. Branch validation remains separate so a same-company, wrong-branch
    # close receives the actionable business error below.
    shift_query = select(Shift).where(
        Shift.id == shift_id,
        Shift.company_id == tenant.company_id,
    )
    shift = (
        await session.execute(shift_query.with_for_update())
    ).scalar_one_or_none()
    if recovery is None:
        shift = require_operational_shift_scope(
            shift,
            company_id=tenant.company_id,
            branch_id=tenant.branch_id,
            terminal_id=tenant.terminal_id,
            operation="closing a shift",
        )
    else:
        shift = _require_recovery_shift_scope(shift, tenant=tenant)
    # ``pos.shift.close`` is the authority for this transition. In the active
    # single-workspace operation, another authorised employee must be able to
    # complete the day if the opener has left. ``opened_by`` remains unchanged,
    # ``closed_by`` records this authenticated closer, and the automatic audit
    # record attributes the mutation to the same current user.
    if shift.status == "closed":
        if recovery is not None:
            raise await _shift_feedback_error(
                session,
                shift,
                issue="recovery_shift_already_closed",
                message="This shift is already closed and cannot receive a new recovery record.",
                next_action=(
                    "Open Shift history and review the existing close. If this was a replay, "
                    "retry the original recovery request with the same Idempotency-Key."
                ),
            )
        if shift.counted_minor is None:
            raise await _shift_feedback_error(
                session,
                shift,
                issue="closed_shift_count_missing",
                message="This shift is already closed, but its saved cash count is missing.",
                next_action=(
                    "Ask the protected owner to reconcile the saved shift record; do not "
                    "submit another closing count."
                ),
            )
        if int(shift.counted_minor) != payload.counted_minor:
            raise await _shift_feedback_error(
                session,
                shift,
                issue="closed_shift_count_mismatch",
                message="This shift was already closed using a different cash count.",
                next_action=(
                    "Open Shift history and use the saved closing record; do not submit "
                    "a second cash count."
                ),
            )
        closed_by = getattr(shift, "closed_by", None)
        return {
            "id": str(shift.id),
            "status": shift.status,
            "variance_minor": shift.variance_minor,
            "opened_by": str(shift.opened_by),
            "closed_by": str(closed_by) if closed_by else None,
            "closed_by_was_opener": closed_by == shift.opened_by if closed_by else None,
        }
    if shift.status != "open":
        raise await _shift_feedback_error(
            session,
            shift,
            issue="shift_not_open",
            message=f"This shift is {shift.status} and cannot be closed again.",
            next_action="Open Shift history and use the existing shift record.",
        )
    is_android_origin = _is_new_protocol_android_shift(shift)
    if recovery is not None and not is_android_origin:
        raise await _shift_feedback_error(
            session,
            shift,
            issue="android_shift_recovery_not_applicable",
            message="Protected Android recovery is not applicable to this shift.",
            next_action=(
                "Use the ordinary Close shift action. Recovery is reserved for a new-protocol "
                "shift opened by an Android tablet that cannot complete its retained close."
            ),
        )
    if (
        is_android_origin
        and recovery is None
        and not _android_shift_close_identity_matches(shift, request)
    ):
        raise await _shift_feedback_error(
            session,
            shift,
            issue="android_shift_close_requires_origin_tablet",
            message=_android_shift_origin_close_message(request),
            next_action=(
                "On the tablet that opened it, sign in as any staff member with "
                "Shift close access, reconnect, let all saved work finish syncing, "
                "then close the shift there. If that app was reinstalled, is stuck, or "
                "the tablet is unavailable, a protected audit owner can use Recover "
                "Android shift after isolating that app and reviewing all server "
                "blockers. Do not open another shift or re-enter sales."
            ),
        )
    unfinished_orders = int(
        (
            await session.execute(
                select(func.count(Order.id)).where(
                    Order.shift_id == shift.id,
                    Order.status.in_(("open", "held")),
                )
            )
        ).scalar_one()
        or 0
    )
    if unfinished_orders:
        raise await _shift_feedback_error(
            session,
            shift,
            issue="unfinished_orders",
            blocker_count=unfinished_orders,
            message=(
                f"This shift cannot close because {unfinished_orders} order(s) are "
                "still open or held."
            ),
            next_action=(
                "Open POS, complete payment or properly void each unfinished order, "
                "then close the shift again."
            ),
        )
    unacknowledged_kitchen_cancellations = int(
        (
            await session.execute(
                select(func.count(OrderLine.id))
                .join(Order, Order.id == OrderLine.order_id)
                .where(
                    Order.shift_id == shift.id,
                    OrderLine.kitchen_released_at.is_not(None),
                    OrderLine.voided_at.is_not(None),
                    OrderLine.kitchen_void_acknowledged_at.is_(None),
                )
            )
        ).scalar_one()
        or 0
    )
    if unacknowledged_kitchen_cancellations:
        raise await _shift_feedback_error(
            session,
            shift,
            issue="unacknowledged_kitchen_cancellations",
            blocker_count=unacknowledged_kitchen_cancellations,
            message=(
                f"This shift cannot close because {unacknowledged_kitchen_cancellations} "
                "kitchen cancellation(s) still need acknowledgement."
            ),
            next_action=(
                "Open KDS, review and acknowledge every cancelled item, then close the shift again."
            ),
        )
    running_sessions = int(
        (
            await session.execute(
                select(func.count(GamingSession.id)).where(
                    GamingSession.shift_id == shift.id,
                    GamingSession.status.in_(("active", "paused")),
                )
            )
        ).scalar_one()
        or 0
    )
    if running_sessions:
        raise await _shift_feedback_error(
            session,
            shift,
            issue="running_gaming_sessions",
            blocker_count=running_sessions,
            message=(
                f"This shift cannot close because {running_sessions} gaming session(s) "
                "are still running or paused."
            ),
            next_action=(
                "Open Gaming, stop each session and finish its billing, then close the shift again."
            ),
        )
    unbilled_sessions = int(
        (
            await session.execute(
                select(func.count(GamingSession.id)).where(
                    GamingSession.shift_id == shift.id,
                    GamingSession.status == "ended",
                    GamingSession.order_id.is_(None),
                )
            )
        ).scalar_one()
        or 0
    )
    if unbilled_sessions:
        raise await _shift_feedback_error(
            session,
            shift,
            issue="unbilled_gaming_sessions",
            blocker_count=unbilled_sessions,
            message=(
                f"This shift cannot close because {unbilled_sessions} stopped gaming "
                "session(s) have not been sent to POS."
            ),
            next_action=(
                "Open Gaming, send every payment-due session to POS and complete or "
                "properly void its bill, then close the shift again."
            ),
        )
    membership_payments_due = int(
        (
            await session.execute(
                select(func.count(MembershipPaymentRequest.id))
                .outerjoin(
                    MembershipPayment,
                    MembershipPayment.request_id == MembershipPaymentRequest.id,
                )
                .outerjoin(
                    MembershipPaymentRequestResolution,
                    MembershipPaymentRequestResolution.request_id == MembershipPaymentRequest.id,
                )
                .where(
                    MembershipPaymentRequest.shift_id == shift.id,
                    MembershipPayment.id.is_(None),
                    MembershipPaymentRequestResolution.id.is_(None),
                )
            )
        ).scalar_one()
        or 0
    )
    if membership_payments_due:
        raise await _shift_feedback_error(
            session,
            shift,
            issue="unresolved_membership_payments",
            blocker_count=membership_payments_due,
            message=(
                f"This shift cannot close because {membership_payments_due} accepted "
                "membership payment task(s) are still unresolved."
            ),
            next_action=(
                "Open Memberships and finish the server-confirmed cash or provider "
                "collection, or ask the protected owner to withdraw or resolve it "
                "after confirming that no money moved."
            ),
        )
    unresolved_refund_recovery_ids = (
        (
            await session.execute(
                select(MembershipRefundAttemptRecovery.id)
                .outerjoin(
                    MembershipRefundAttemptResolution,
                    MembershipRefundAttemptResolution.recovery_id
                    == MembershipRefundAttemptRecovery.id,
                )
                .where(
                    MembershipRefundAttemptRecovery.company_id == shift.company_id,
                    MembershipRefundAttemptRecovery.source_branch_id == shift.branch_id,
                    MembershipRefundAttemptRecovery.source_terminal_id == shift.terminal_id,
                    MembershipRefundAttemptRecovery.source_shift_id == shift.id,
                    MembershipRefundAttemptResolution.id.is_(None),
                )
                .order_by(MembershipRefundAttemptRecovery.registered_at)
                .with_for_update(of=MembershipRefundAttemptRecovery)
            )
        )
        .scalars()
        .all()
    )
    if unresolved_refund_recovery_ids:
        first_recovery_id = unresolved_refund_recovery_ids[0]
        recovery_count = len(unresolved_refund_recovery_ids)
        raise await _shift_feedback_error(
            session,
            shift,
            issue="unresolved_membership_refund_recovery",
            blocker_count=recovery_count,
            message=(
                f"This shift cannot close because {recovery_count} saved membership "
                "refund recovery task(s) are unresolved."
            ),
            next_action=(
                "Open Memberships > Refund Recovery and ask the protected owner to "
                f"verify whether money moved before resolving task {first_recovery_id}. "
                "Do not repeat the refund."
            ),
        )
    membership_refunds_due = int(
        (
            await session.execute(
                select(func.count(MembershipRefund.id))
                .outerjoin(
                    MembershipRefundSettlement,
                    MembershipRefundSettlement.refund_id == MembershipRefund.id,
                )
                .outerjoin(
                    MembershipRefundResolution,
                    MembershipRefundResolution.refund_id == MembershipRefund.id,
                )
                .where(
                    MembershipRefund.shift_id == shift.id,
                    MembershipRefundSettlement.id.is_(None),
                    MembershipRefundResolution.id.is_(None),
                )
            )
        ).scalar_one()
        or 0
    )
    if membership_refunds_due:
        raise await _shift_feedback_error(
            session,
            shift,
            issue="unresolved_membership_refunds",
            blocker_count=membership_refunds_due,
            message=(
                f"This shift cannot close because {membership_refunds_due} accepted "
                "membership refund task(s) are still unresolved."
            ),
            next_action=(
                "Open Memberships and finish the server-confirmed cash handover or "
                "provider payout, or ask the protected owner to resolve it after "
                "confirming that no money moved."
            ),
        )
    pos_refunds_due = int(
        (
            await session.execute(
                select(func.count(PosRefundRequest.id))
                .outerjoin(Refund, Refund.request_id == PosRefundRequest.id)
                .outerjoin(
                    PosRefundWithdrawal,
                    PosRefundWithdrawal.refund_request_id == PosRefundRequest.id,
                )
                .where(
                    PosRefundRequest.shift_id == shift.id,
                    Refund.id.is_(None),
                    PosRefundWithdrawal.id.is_(None),
                )
            )
        ).scalar_one()
        or 0
    )
    if pos_refunds_due:
        raise await _shift_feedback_error(
            session,
            shift,
            issue="unresolved_pos_refunds",
            blocker_count=pos_refunds_due,
            message=(
                f"This shift cannot close because {pos_refunds_due} accepted POS "
                "refund(s) are still unresolved."
            ),
            next_action=(
                "Open Refunds and finish the server-confirmed cash handover or provider "
                "payout, or ask the protected owner to resolve it after confirming that "
                "no money moved."
            ),
        )
    shift.closed_at = datetime.now(timezone.utc)
    shift.closed_by = tenant.user_id
    shift.counted_minor = payload.counted_minor
    shift.variance_minor = payload.counted_minor - (shift.expected_minor or 0)
    shift.status = "closed"
    result = {
        "id": str(shift.id),
        "status": shift.status,
        "variance_minor": shift.variance_minor,
        "opened_by": str(shift.opened_by),
        "closed_by": str(shift.closed_by),
        "closed_by_was_opener": shift.closed_by == shift.opened_by,
    }
    if recovery is None:
        record_operation(
            session, company_id=tenant.company_id, actor_user_id=tenant.user_id,
            terminal_id=tenant.terminal_id, action="shift_closed", entity_type="Shift",
            entity_id=shift.id, before={"status": "open"},
            after={"status": "closed", "counted_minor": int(shift.counted_minor),
                   "expected_minor": int(shift.expected_minor or 0),
                   "variance_minor": int(shift.variance_minor),
                   "closed_by": str(shift.closed_by)},
        )
    if recovery is not None:
        result["recovery_close"] = True
        session.add(
            AuditLog(
                actor_user_id=tenant.user_id,
                company_id=tenant.company_id,
                action="shift_android_origin_recovery_close",
                entity_type="Shift",
                entity_id=str(shift.id),
                before={
                    "status": "open",
                    "terminal_id": str(shift.terminal_id),
                    "opened_by": str(shift.opened_by),
                    "opened_at": shift.opened_at.isoformat(),
                    "opening_protocol_revision": shift.opening_protocol_revision,
                    "opening_client_platform": shift.opening_client_platform,
                    "opening_client_installation_recorded": (
                        shift.opening_client_installation_id is not None
                    ),
                    "expected_minor": int(shift.expected_minor or 0),
                },
                after={
                    "status": "closed",
                    "closed_by": str(shift.closed_by),
                    "counted_minor": int(shift.counted_minor),
                    "variance_minor": int(shift.variance_minor),
                    "server_blockers_checked": True,
                    "origin_tablet_quarantined": True,
                    "recovery_actor_terminal_id": str(tenant.terminal_id),
                    "cross_terminal_recovery": shift.terminal_id != tenant.terminal_id,
                },
                terminal_id=tenant.terminal_id,
                reason=recovery.reason,
            )
        )
    return result


@router.post("/shifts/{shift_id}/close")
async def close_shift(
    shift_id: UUID,
    payload: ShiftCloseRequest,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("pos.shift.close")),
    request: Request = None,
) -> dict:
    """Close normally; Android-origin shifts must retain their causal tablet key."""
    return await _close_shift_impl(
        shift_id,
        payload,
        session,
        tenant,
        request,
    )


@router.post("/shifts/{shift_id}/recover-close")
async def recover_android_shift_close(
    shift_id: UUID,
    payload: ShiftRecoveryCloseRequest,
    session: SessionDep,
    request: Request,
    tenant: TenantContext = Depends(requires("pos.shift.close")),
) -> dict:
    """Audited last-resort close when an Android shift cannot close itself.

    The normal close path remains available to every authorised employee. Only
    the designated audit owner may cross the originating-tablet boundary, and
    only after explicitly attesting that the app is quarantined. The ordinary
    server blockers still run inside the same locked shift transaction.
    """
    if not tenant.audit_access:
        raise ForbiddenError(
            "Only the protected audit owner can recover an Android-origin shift. "
            "Use the tablet's ordinary Close shift action or ask the protected owner."
        )
    if tenant.terminal_id is None:
        raise BusinessRuleError("X-Terminal-Id header required before recovering a shift.")
    idempotency_key, request_hash = _require_idempotency(request)
    existing_response = await check_or_reserve(
        session,
        key=idempotency_key,
        request_hash=request_hash,
        user_id=tenant.user_id,
        terminal_id=tenant.terminal_id,
    )
    if existing_response:
        return existing_response["body"]

    result = await _close_shift_impl(
        shift_id,
        ShiftCloseRequest(counted_minor=payload.counted_minor),
        session,
        tenant,
        request,
        recovery=payload,
    )
    await session.flush()
    await store_response(
        session,
        key=idempotency_key,
        status_code=status.HTTP_200_OK,
        body=result,
    )
    return result
