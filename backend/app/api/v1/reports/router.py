"""Reports endpoints — daily, monthly, quarterly, yearly P&L.

Powered by app/services/reports/aggregator.py — real SQL aggregation against
orders, payments, and expenses. Event tickets contribute operational counts;
only their linked paid POS orders contribute financial values.
"""

from __future__ import annotations

import csv
import io
import re
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select

from app.core.db import SessionDep
from app.core.errors import BusinessRuleError
from app.core.permissions import has_permission, requires
from app.core.roles import has_owner_role
from app.core.tenant import TenantContext
from app.core.timezone import company_timezone, local_date_bounds_utc, local_today
from app.models import (
    Branch,
    Company,
    Event,
    EventTicket,
    MenuItem,
    Order,
    OrderLine,
    Refund,
)
from app.services.reports import (
    PnLReport,
    ReportsAggregator,
    month_range,
    parse_fiscal_year_start,
)
from app.services.reports.overview_csv import serialize_overview_csv, serialize_station_hours_csv
from app.services.pos.receipt_correction_projection import period_corrections
from app.services.reports.overview import (
    POS_LOCAL_HOUR_PROFILE_BASIS,
    ReportsOverviewService,
)
from app.services.reports.station_hours import (
    load_station_history,
    load_station_hours,
    load_station_service_hours,
)

router = APIRouter()


def _current_indian_fiscal_period(today: date) -> tuple[str, int]:
    start_year = today.year if today.month >= 4 else today.year - 1
    fiscal_year = f"{start_year}-{str(start_year + 1)[-2:]}"
    fiscal_quarter = ((today.month - 4) % 12) // 3 + 1
    return fiscal_year, fiscal_quarter


# ----------------------------- response shapes -----------------------------
class RevenueDTO(BaseModel):
    food_minor: int
    gaming_minor: int
    hookah_minor: int
    event_tickets_minor: int
    memberships_minor: int
    delivery_aggregator_minor: int
    other_minor: int
    manual_collections_minor: int
    discounts_and_points_redeemed_minor: int
    rounding_income_minor: int
    rounding_expense_minor: int
    round_off_minor: int
    total_minor: int


class TaxDTO(BaseModel):
    cgst_minor: int
    sgst_minor: int
    igst_minor: int
    cess_minor: int
    total_minor: int


class PaymentsDTO(BaseModel):
    cash_minor: int
    upi_minor: int
    card_minor: int
    bank_minor: int
    qr_minor: int
    wallet_minor: int
    other_minor: int
    total_minor: int


class ExpenseLineDTO(BaseModel):
    category: str
    amount_minor: int


class TenderReclassificationRead(BaseModel):
    id: UUID
    branch_id: UUID
    business_date: date
    business_timezone: str
    kind: Literal["applied", "unresolved"]
    cash_delta_minor: int
    upi_delta_minor: int
    total_difference_minor: int
    basis: Literal["unallocated_owner_attestation"]
    recorded_at: datetime


class ReportDTO(BaseModel):
    effective_gross_revenue_minor: int = 0
    effective_upi_received_minor: int = 0
    receipt_corrections_minor: int = 0
    receipt_corrections_count: int = 0
    original_orders_count: int = 0
    corrected_cohort_orders_count: int = 0
    accounting_basis: Literal["operational_receipt"] = "operational_receipt"
    branch_id: UUID | None
    period: Literal["daily", "monthly", "quarterly", "yearly", "custom"]
    label: str
    period_start: date
    period_end: date
    fiscal_year: str

    orders_count: int
    tickets_count: int
    avg_ticket_minor: int
    unissued_paid_orders_count: int

    revenue: RevenueDTO
    tax_collected: TaxDTO
    tender_reclassifications: list[TenderReclassificationRead] = Field(default_factory=list)
    payments_received: PaymentsDTO
    # Same value as revenue.manual_collections_minor, repeated at the report
    # level so exports and accounting clients cannot mistake it for an order.
    manual_collections_minor: int
    tips_collected_minor: int
    refunds_issued_minor: int
    settled_refunds_issued_minor: int
    membership_refunds_issued_minor: int
    refunded_tips_minor: int
    net_payments_received_minor: int
    expenses: list[ExpenseLineDTO] = Field(default_factory=list)
    expense_total_minor: int
    cogs_minor: int
    # Straight-line equipment depreciation for this period, already
    # subtracted from net_profit_minor below — see
    # app/services/accounting/depreciation.py.
    depreciation_minor: int

    gross_revenue_minor: int
    net_revenue_minor: int
    gross_profit_minor: int
    net_profit_minor: int


class OverviewRevenueBySourceDTO(BaseModel):
    receipt_corrections_minor: int = 0
    effective_total_minor: int = 0
    basis: Literal["operational_receipt_source_aggregate"] = (
        "operational_receipt_source_aggregate"
    )
    food_minor: int
    gaming_minor: int
    hookah_minor: int
    event_tickets_minor: int
    memberships_minor: int
    delivery_aggregator_minor: int
    other_minor: int
    manual_collections_minor: int
    # Signed order-level discount/points/rounding reconciliation. It is not a
    # drawable positive source slice and must remain separate from the donut
    # denominator below.
    adjustments_minor: int
    positive_source_denominator_minor: int
    total_minor: int
    reconciles_to_gross: Literal[True] = True


class OverviewPaymentsDTO(BaseModel):
    basis: Literal["settlement_method_collections"] = (
        "settlement_method_collections"
    )
    cash_minor: int
    upi_minor: int
    card_minor: int
    bank_minor: int
    qr_minor: int
    wallet_minor: int
    other_minor: int
    total_minor: int


class OverviewLinkedCustomersDTO(BaseModel):
    basis: Literal["current_order_linkage"] = "current_order_linkage"
    distinct_linked_customers_count: int
    linked_orders_count: int
    unlinked_orders_count: int


class OverviewLocalHourPointDTO(BaseModel):
    hour: int = Field(ge=0, le=23)
    revenue_minor: int
    orders_count: int = Field(ge=0)


class OverviewLocalHourAvailableDTO(BaseModel):
    availability: Literal["available"] = "available"
    timezone: str
    business_date: date
    day_length_minutes: int
    basis: Literal["pos_sales_tip_exclusive_local_hour_profile"] = (
        POS_LOCAL_HOUR_PROFILE_BASIS
    )
    reconciles_to_daily_gross: Literal[False] = False
    total_revenue_minor: int
    total_orders_count: int
    points: list[OverviewLocalHourPointDTO]


class OverviewLocalHourUnavailableDTO(BaseModel):
    availability: Literal["unavailable"] = "unavailable"
    reason: Literal["multi_day_range"] = "multi_day_range"


OverviewLocalHourDTO = Annotated[
    OverviewLocalHourAvailableDTO | OverviewLocalHourUnavailableDTO,
    Field(discriminator="availability"),
]


class ReportsOverviewDTO(BaseModel):
    effective_gross_revenue_minor: int = 0
    receipt_corrections_minor: int = 0
    effective_upi_received_minor: int = 0
    schema_version: Literal["reports.overview.v1"] = "reports.overview.v1"
    branch_id: UUID
    period_start: date
    period_end: date
    timezone: str
    snapshot_at: datetime
    accounting_basis: Literal["operational_receipt"] = "operational_receipt"
    gross_revenue_minor: int
    orders_count: int = Field(ge=0)
    sessions_started_count: int = Field(ge=0)
    sessions_basis: Literal["non_cancelled_sessions_started"] = (
        "non_cancelled_sessions_started"
    )
    revenue_by_source: OverviewRevenueBySourceDTO
    payments_received: OverviewPaymentsDTO
    linked_customers: OverviewLinkedCustomersDTO
    local_hour_profile: OverviewLocalHourDTO


class OverviewTopProductDTO(BaseModel):
    menu_item_id: UUID
    name: str = Field(min_length=1, max_length=200)
    product_type: str = Field(min_length=1, max_length=20)
    quantity_sold: str = Field(pattern=r"^[0-9]+(?:\.[0-9]{1,3})?$")
    gross_line_sales_minor: int


class OverviewTopProductsDTO(BaseModel):
    basis: Literal["gross_settled_pos_line_sales"] = "gross_settled_pos_line_sales"
    refunds_basis: Literal["included_original_sales_no_refund_deduction"] = (
        "included_original_sales_no_refund_deduction"
    )
    reconciles_to_gross: Literal[False] = False
    limit: Literal[5] = 5
    rows: list[OverviewTopProductDTO] = Field(max_length=5)


class OverviewDeviceUsageRowDTO(BaseModel):
    device_type: str = Field(min_length=1, max_length=20)
    completed_sessions_count: int = Field(ge=1)
    play_elapsed_ms: int | None = Field(ge=0)
    unknown_play_sessions_count: int = Field(ge=0)


class OverviewDeviceUsageDTO(BaseModel):
    basis: Literal["non_cancelled_sessions_ended_in_period"] = (
        "non_cancelled_sessions_ended_in_period"
    )
    grouping: Literal["device_type"] = "device_type"
    time_basis: Literal["whole_session_pause_adjusted_elapsed_ms"] = (
        "whole_session_pause_adjusted_elapsed_ms"
    )
    rows: list[OverviewDeviceUsageRowDTO]


class ReportsOverviewV2DTO(ReportsOverviewDTO):
    schema_version: Literal["reports.overview.v2"] = "reports.overview.v2"
    top_products: OverviewTopProductsDTO
    device_usage: OverviewDeviceUsageDTO


class StationHoursRowDTO(BaseModel):
    station_id: UUID
    station_code: str
    station_name: str
    verified_play_ms: int = Field(ge=0)
    verified_sessions_count: int = Field(ge=0)


class StationHoursDTO(BaseModel):
    branch_id: UUID
    period_start: date
    period_end: date
    timezone: str
    verified_play_ms: int = Field(ge=0)
    verified_sessions_count: int = Field(ge=0)
    unallocated_sessions_count: int = Field(ge=0)
    stations: list[StationHoursRowDTO]


class StationSessionContributionDTO(BaseModel):
    session_id: UUID
    completed_at: datetime
    verified_play_ms: int = Field(ge=0)


class StationHistoryDTO(BaseModel):
    branch_id: UUID
    station_id: UUID
    period_start: date
    period_end: date
    timezone: str
    sessions: list[StationSessionContributionDTO]
    has_more: bool


class StationServiceDTO(BaseModel):
    branch_id: UUID
    station_id: UUID
    can_record: bool
    serviced_at: datetime | None
    verified_play_ms: int = Field(ge=0)
    boundary_sessions: int = Field(ge=0)
    unverified_branch_sessions: int = Field(ge=0)


ReportsOverviewResponseDTO = Annotated[
    ReportsOverviewDTO | ReportsOverviewV2DTO,
    Field(discriminator="schema_version"),
]


class TaxComplianceIssueDTO(BaseModel):
    severity: Literal["critical", "warning", "info"]
    area: str
    title: str
    detail: str
    count: int = 0
    action: str


class TaxComplianceDTO(BaseModel):
    branch_id: UUID
    period_start: date
    period_end: date
    company_gst_registered: bool
    gstin: str | None
    checked_orders: int
    checked_order_lines: int
    taxable_minor: int
    gst_collected_minor: int
    aggregator_delivery_minor: int
    event_ticket_revenue_minor: int
    critical_count: int
    warning_count: int
    info_count: int
    issues: list[TaxComplianceIssueDTO]


def _to_dto(r: PnLReport) -> ReportDTO:
    return ReportDTO(
        effective_gross_revenue_minor=r.effective_gross_revenue_minor,
        effective_upi_received_minor=r.effective_upi_received_minor,
        receipt_corrections_minor=r.receipt_corrections_minor,
        receipt_corrections_count=r.receipt_corrections_count,
        original_orders_count=r.original_orders_count,
        corrected_cohort_orders_count=r.corrected_cohort_orders_count,
        accounting_basis="operational_receipt",
        branch_id=r.branch_id,
        period=r.period,
        label=r.label,
        period_start=r.period_start,
        period_end=r.period_end,
        fiscal_year=r.fiscal_year,
        orders_count=r.orders_count,
        tickets_count=r.tickets_count,
        avg_ticket_minor=r.avg_ticket_minor,
        unissued_paid_orders_count=r.unissued_paid_orders_count,
        revenue=RevenueDTO(
            food_minor=r.revenue.food_minor,
            gaming_minor=r.revenue.gaming_minor,
            hookah_minor=r.revenue.hookah_minor,
            event_tickets_minor=r.revenue.event_tickets_minor,
            memberships_minor=r.revenue.memberships_minor,
            delivery_aggregator_minor=r.revenue.delivery_aggregator_minor,
            other_minor=r.revenue.other_minor,
            manual_collections_minor=r.revenue.manual_collections_minor,
            discounts_and_points_redeemed_minor=r.revenue.discounts_and_points_redeemed_minor,
            rounding_income_minor=r.revenue.rounding_income_minor,
            rounding_expense_minor=r.revenue.rounding_expense_minor,
            round_off_minor=r.revenue.round_off_minor,
            total_minor=r.revenue.total_minor,
        ),
        tax_collected=TaxDTO(
            cgst_minor=r.tax_collected.cgst_minor,
            sgst_minor=r.tax_collected.sgst_minor,
            igst_minor=r.tax_collected.igst_minor,
            cess_minor=r.tax_collected.cess_minor,
            total_minor=r.tax_collected.total_minor,
        ),
        tender_reclassifications=r.tender_reclassifications,
        payments_received=PaymentsDTO(
            cash_minor=r.payments_received.cash_minor,
            upi_minor=r.payments_received.upi_minor,
            card_minor=r.payments_received.card_minor,
            bank_minor=r.payments_received.bank_minor,
            qr_minor=r.payments_received.qr_minor,
            wallet_minor=r.payments_received.wallet_minor,
            other_minor=r.payments_received.other_minor,
            total_minor=r.payments_received.total_minor,
        ),
        manual_collections_minor=r.manual_collections_minor,
        tips_collected_minor=r.tips_collected_minor,
        refunds_issued_minor=r.refunds_issued_minor,
        settled_refunds_issued_minor=r.settled_refunds_issued_minor,
        membership_refunds_issued_minor=r.membership_refunds_issued_minor,
        refunded_tips_minor=r.refunded_tips_minor,
        net_payments_received_minor=r.net_payments_received_minor,
        expenses=[
            ExpenseLineDTO(category=e.category, amount_minor=e.amount_minor)
            for e in r.expenses
        ],
        expense_total_minor=r.expense_total_minor,
        cogs_minor=r.cogs_minor,
        depreciation_minor=r.depreciation_minor,
        gross_revenue_minor=r.gross_revenue_minor,
        net_revenue_minor=r.net_revenue_minor,
        gross_profit_minor=r.gross_profit_minor,
        net_profit_minor=r.net_profit_minor,
    )


# ----------------------------- endpoints -----------------------------
def _selected_branch_id(tenant: TenantContext) -> UUID:
    if tenant.branch_id is None:
        raise BusinessRuleError("a selected branch is required for this report")
    return tenant.branch_id


def _require_report_range(from_date: date, to_date: date, label: str) -> None:
    if to_date < from_date:
        raise BusinessRuleError("to_date must be on or after from_date")
    if (to_date - from_date).days > 365:
        raise BusinessRuleError(f"report {label} range cannot exceed 366 calendar dates")


async def _station_report_range(
    session: SessionDep, tenant: TenantContext, from_date: date, to_date: date,
) -> tuple[UUID, str, datetime, datetime]:
    branch_id = _selected_branch_id(tenant)
    _require_report_range(from_date, to_date, "station hours")
    timezone_name = await company_timezone(session, tenant.company_id)
    try:
        start_at, end_at = local_date_bounds_utc(from_date, to_date, timezone_name)
    except OverflowError as exc:
        raise BusinessRuleError("date range falls outside the supported calendar") from exc
    return branch_id, timezone_name, start_at, end_at


@router.get("/station-hours", response_model=StationHoursDTO)
async def station_hours_report(
    session: SessionDep,
    from_date: date,
    to_date: date,
    tenant: TenantContext = Depends(requires("analytics.read")),
) -> StationHoursDTO:
    """Pause-adjusted play by physical station for sessions completed in this period."""
    branch_id, timezone_name, start_at, end_at = await _station_report_range(
        session, tenant, from_date, to_date,
    )
    result = await load_station_hours(
        session,
        company_id=tenant.company_id,
        branch_id=branch_id,
        start_at=start_at,
        end_at=end_at,
    )
    return StationHoursDTO(
        branch_id=branch_id,
        period_start=from_date,
        period_end=to_date,
        timezone=timezone_name,
        verified_play_ms=result.verified_play_ms,
        verified_sessions_count=result.verified_sessions_count,
        unallocated_sessions_count=result.unallocated_sessions_count,
        stations=[
            StationHoursRowDTO(
                station_id=row.station_id,
                station_code=row.station_code,
                station_name=row.station_name,
                verified_play_ms=row.verified_play_ms,
                verified_sessions_count=row.verified_sessions_count,
            )
            for row in result.stations
        ],
    )


@router.get("/station-hours/{station_id}/sessions", response_model=StationHistoryDTO)
async def station_history_report(
    station_id: UUID,
    session: SessionDep,
    from_date: date,
    to_date: date,
    tenant: TenantContext = Depends(requires("analytics.read")),
) -> StationHistoryDTO:
    branch_id, timezone_name, start_at, end_at = await _station_report_range(
        session, tenant, from_date, to_date,
    )
    contributions, has_more = await load_station_history(
        session,
        company_id=tenant.company_id,
        branch_id=branch_id,
        start_at=start_at,
        end_at=end_at,
        station_id=station_id,
    )
    return StationHistoryDTO(
        branch_id=branch_id,
        station_id=station_id,
        period_start=from_date,
        period_end=to_date,
        timezone=timezone_name,
        sessions=[
            StationSessionContributionDTO(
                session_id=row.session_id, completed_at=row.completed_at,
                verified_play_ms=row.verified_play_ms,
            )
            for row in contributions
        ],
        has_more=has_more,
    )


@router.get("/station-hours/{station_id}/service", response_model=StationServiceDTO)
async def station_service_report(
    station_id: UUID,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("analytics.read")),
) -> StationServiceDTO:
    branch_id = _selected_branch_id(tenant)
    hours = await load_station_service_hours(
        session, company_id=tenant.company_id, branch_id=branch_id, station_id=station_id,
    )
    can_record = has_owner_role(tenant.roles) and await has_permission(
        session, tenant, "gaming.write",
    )
    return StationServiceDTO(
        branch_id=branch_id, station_id=station_id, can_record=can_record,
        serviced_at=hours.serviced_at, verified_play_ms=hours.verified_play_ms,
        boundary_sessions=hours.boundary_sessions,
        unverified_branch_sessions=hours.unverified_branch_sessions,
    )


@router.get("/station-hours.csv", response_class=Response)
async def station_hours_csv(
    session: SessionDep,
    from_date: date,
    to_date: date,
    tenant: TenantContext = Depends(requires("analytics.read", "analytics.export")),
) -> Response:
    report = await station_hours_report(session, from_date, to_date, tenant)
    filename = f"station-hours-{report.period_start.isoformat()}-{report.period_end.isoformat()}.csv"
    return Response(
        content=serialize_station_hours_csv(report),
        media_type="text/csv; charset=utf-8",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.get("/overview", response_model=ReportsOverviewResponseDTO)
async def overview_report(
    session: SessionDep,
    from_date: date | None = None,
    to_date: date | None = None,
    schema_version: Literal["reports.overview.v1", "reports.overview.v2"] = (
        "reports.overview.v1"
    ),
    tenant: TenantContext = Depends(requires("analytics.read")),
) -> ReportsOverviewDTO | ReportsOverviewV2DTO:
    """Reduced analytics-safe operational overview for one selected branch."""

    return await _load_overview_dto(
        session=session, tenant=tenant, from_date=from_date, to_date=to_date,
        schema_version=schema_version,
    )


@router.get("/overview.csv", response_class=Response)
async def overview_csv(
    session: SessionDep,
    from_date: date | None = None,
    to_date: date | None = None,
    tenant: TenantContext = Depends(requires("analytics.read", "analytics.export")),
) -> Response:
    """Download the same v2 Overview cohort; this is not a full sales ledger."""
    overview = await _load_overview_dto(
        session=session, tenant=tenant, from_date=from_date, to_date=to_date,
        schema_version="reports.overview.v2",
    )
    if not isinstance(overview, ReportsOverviewV2DTO):
        raise RuntimeError("CSV requires the complete Reports Overview v2 projection")
    filename = (
        f"reports-overview-{overview.period_start.isoformat()}-"
        f"{overview.period_end.isoformat()}.csv"
    )
    return Response(
        content=serialize_overview_csv(overview),
        media_type="text/csv; charset=utf-8",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


async def _load_overview_dto(
    *,
    session: SessionDep,
    tenant: TenantContext,
    from_date: date | None,
    to_date: date | None,
    schema_version: Literal["reports.overview.v1", "reports.overview.v2"],
) -> ReportsOverviewDTO | ReportsOverviewV2DTO:
    """Shared branch/date admission and explicit analytics-safe projection mapping."""
    branch_id = _selected_branch_id(tenant)
    timezone_name = await company_timezone(session, tenant.company_id)
    if (from_date is None) != (to_date is None):
        raise BusinessRuleError(
            "from_date and to_date must either both be provided or both be omitted"
        )
    if from_date is None:
        period_start = period_end = local_today(timezone_name)
    else:
        period_start = from_date
        period_end = to_date
    _require_report_range(period_start, period_end, "overview")

    projection = await ReportsOverviewService(session).load(
        company_id=tenant.company_id,
        branch_id=branch_id,
        period_start=period_start,
        period_end=period_end,
        timezone_name=timezone_name,
        include_panels=schema_version == "reports.overview.v2",
    )
    report = projection.report
    revenue = report.revenue
    positive_source_denominator = sum(
        max(0, value)
        for value in (
            revenue.food_minor,
            revenue.gaming_minor,
            revenue.hookah_minor,
            revenue.event_tickets_minor,
            revenue.memberships_minor,
            revenue.delivery_aggregator_minor,
            revenue.other_minor,
            revenue.manual_collections_minor,
        )
    )
    revenue_sources = OverviewRevenueBySourceDTO(
        receipt_corrections_minor=report.receipt_corrections_minor,
        effective_total_minor=report.effective_gross_revenue_minor,
        food_minor=revenue.food_minor,
        gaming_minor=revenue.gaming_minor,
        hookah_minor=revenue.hookah_minor,
        event_tickets_minor=revenue.event_tickets_minor,
        memberships_minor=revenue.memberships_minor,
        delivery_aggregator_minor=revenue.delivery_aggregator_minor,
        other_minor=revenue.other_minor,
        manual_collections_minor=revenue.manual_collections_minor,
        adjustments_minor=(
            -revenue.discounts_and_points_redeemed_minor
            + revenue.round_off_minor
        ),
        positive_source_denominator_minor=positive_source_denominator,
        total_minor=report.gross_revenue_minor,
    )
    payments = report.payments_received
    local_hour = projection.local_hour_profile
    if local_hour is None:
        local_hour_dto: OverviewLocalHourDTO = OverviewLocalHourUnavailableDTO()
    else:
        local_hour_dto = OverviewLocalHourAvailableDTO(
            timezone=local_hour.timezone,
            business_date=local_hour.business_date,
            day_length_minutes=local_hour.day_length_minutes,
            total_revenue_minor=local_hour.total_revenue_minor,
            total_orders_count=local_hour.total_orders_count,
            points=[
                OverviewLocalHourPointDTO(
                    hour=point.hour,
                    revenue_minor=point.revenue_minor,
                    orders_count=point.orders_count,
                )
                for point in local_hour.points
            ],
        )
    overview = ReportsOverviewDTO(
        effective_gross_revenue_minor=report.effective_gross_revenue_minor,
        receipt_corrections_minor=report.receipt_corrections_minor,
        effective_upi_received_minor=report.effective_upi_received_minor,
        branch_id=branch_id,
        period_start=period_start,
        period_end=period_end,
        timezone=projection.timezone,
        snapshot_at=projection.snapshot_at,
        gross_revenue_minor=report.gross_revenue_minor,
        orders_count=report.orders_count,
        sessions_started_count=projection.sessions_started_count,
        revenue_by_source=revenue_sources,
        payments_received=OverviewPaymentsDTO(
            cash_minor=payments.cash_minor,
            upi_minor=payments.upi_minor,
            card_minor=payments.card_minor,
            bank_minor=payments.bank_minor,
            qr_minor=payments.qr_minor,
            wallet_minor=payments.wallet_minor,
            other_minor=payments.other_minor,
            total_minor=payments.total_minor,
        ),
        linked_customers=OverviewLinkedCustomersDTO(
            distinct_linked_customers_count=(
                projection.linked_customers.distinct_linked_customers_count
            ),
            linked_orders_count=projection.linked_customers.linked_orders_count,
            unlinked_orders_count=projection.linked_customers.unlinked_orders_count,
        ),
        local_hour_profile=local_hour_dto,
    )
    if schema_version == "reports.overview.v1":
        return overview
    panels = projection.panels
    if panels is None:
        raise RuntimeError("Reports Overview v2 panels were not loaded")
    return ReportsOverviewV2DTO(
        **overview.model_dump(exclude={"schema_version"}),
        top_products=OverviewTopProductsDTO(
            rows=[
                OverviewTopProductDTO(
                    menu_item_id=row.menu_item_id,
                    name=row.name,
                    product_type=row.product_type,
                    quantity_sold=format(row.quantity_sold, "f"),
                    gross_line_sales_minor=row.gross_line_sales_minor,
                )
                for row in panels.top_products
            ]
        ),
        device_usage=OverviewDeviceUsageDTO(
            rows=[
                OverviewDeviceUsageRowDTO(
                    device_type=row.device_type,
                    completed_sessions_count=row.completed_sessions_count,
                    play_elapsed_ms=row.play_elapsed_ms,
                    unknown_play_sessions_count=row.unknown_play_sessions_count,
                )
                for row in panels.device_usage
            ]
        ),
    )


@router.get("/daily", response_model=ReportDTO)
async def daily_report(
    session: SessionDep,
    on_date: date | None = None,
    tenant: TenantContext = Depends(requires("finance.read")),
) -> ReportDTO:
    """P&L for a single day. Defaults to today if on_date is omitted."""
    timezone_name = await company_timezone(session, tenant.company_id)
    d = on_date or local_today(timezone_name)
    agg = ReportsAggregator(session)
    rep = await agg.aggregate_daily(
        company_id=tenant.company_id,
        branch_id=_selected_branch_id(tenant),
        d=d,
    )
    return _to_dto(rep)


@router.get("/monthly", response_model=ReportDTO)
async def monthly_report(
    session: SessionDep,
    yyyy_mm: str | None = None,
    tenant: TenantContext = Depends(requires("finance.read")),
) -> ReportDTO:
    """P&L for a calendar month. Defaults to the current month."""
    timezone_name = await company_timezone(session, tenant.company_id)
    yyyy_mm = yyyy_mm or local_today(timezone_name).strftime("%Y-%m")
    if len(yyyy_mm) != 7 or yyyy_mm[4] != "-":
        raise BusinessRuleError("yyyy_mm must look like '2026-06'")
    agg = ReportsAggregator(session)
    rep = await agg.aggregate_monthly(
        company_id=tenant.company_id,
        branch_id=_selected_branch_id(tenant),
        yyyy_mm=yyyy_mm,
    )
    return _to_dto(rep)


@router.get("/quarterly", response_model=ReportDTO)
async def quarterly_report(
    session: SessionDep,
    fy: str | None = None,
    q: int | None = None,
    tenant: TenantContext = Depends(requires("finance.read")),
) -> ReportDTO:
    """P&L for one Indian fiscal quarter. Defaults to the current quarter."""
    timezone_name = await company_timezone(session, tenant.company_id)
    current_fy, current_q = _current_indian_fiscal_period(
        local_today(timezone_name)
    )
    fy = fy or current_fy
    q = q or current_q
    if q not in (1, 2, 3, 4):
        raise BusinessRuleError("q must be 1, 2, 3 or 4")
    parse_fiscal_year_start(fy)
    agg = ReportsAggregator(session)
    rep = await agg.aggregate_quarterly(
        company_id=tenant.company_id,
        branch_id=_selected_branch_id(tenant),
        fy=fy,
        q=q,
    )
    return _to_dto(rep)


@router.get("/yearly", response_model=ReportDTO)
async def yearly_report(
    session: SessionDep,
    fy: str | None = None,
    tenant: TenantContext = Depends(requires("finance.read")),
) -> ReportDTO:
    """P&L for an Indian fiscal year. Defaults to the current fiscal year."""
    timezone_name = await company_timezone(session, tenant.company_id)
    fy = fy or _current_indian_fiscal_period(local_today(timezone_name))[0]
    parse_fiscal_year_start(fy)
    agg = ReportsAggregator(session)
    rep = await agg.aggregate_yearly(
        company_id=tenant.company_id,
        branch_id=_selected_branch_id(tenant),
        fy=fy,
    )
    return _to_dto(rep)


@router.get("/range", response_model=ReportDTO)
async def range_report(
    from_date: date,
    to_date: date,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("finance.read")),
) -> ReportDTO:
    """P&L for an arbitrary date range."""
    if to_date < from_date:
        raise BusinessRuleError("to_date must be on or after from_date")
    agg = ReportsAggregator(session)
    rep = await agg.aggregate(
        company_id=tenant.company_id,
        period_start=from_date,
        period_end=to_date,
        period="custom",
        label=f"{from_date.isoformat()} → {to_date.isoformat()}",
        branch_id=_selected_branch_id(tenant),
    )
    return _to_dto(rep)


# ===========================================================================
# GST health check
# ===========================================================================
_GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
_PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
_STATE_CODE_RE = re.compile(r"^[0-9]{2}$")


def _issue(
    issues: list[TaxComplianceIssueDTO],
    *,
    severity: Literal["critical", "warning", "info"],
    area: str,
    title: str,
    detail: str,
    action: str,
    count: int = 0,
) -> None:
    if count == 0 and severity != "info":
        return
    issues.append(
        TaxComplianceIssueDTO(
            severity=severity,
            area=area,
            title=title,
            detail=detail,
            count=count,
            action=action,
        )
    )


def _is_aggregator(delivery_via: str | None) -> bool:
    return bool(delivery_via and delivery_via.lower() != "inhouse")


def _registered_for_gst(company: Company | None) -> bool:
    if not company:
        return False
    return (company.gst_registration_type or "regular") != "unregistered"


@router.get("/tax-compliance", response_model=TaxComplianceDTO)
async def tax_compliance(
    session: SessionDep,
    from_date: date | None = None,
    to_date: date | None = None,
    tenant: TenantContext = Depends(requires("analytics.read")),
) -> TaxComplianceDTO:
    """Owner-facing GST sanity check for a reporting period.

    This does not file a return. It highlights configuration and data problems
    before the accountant exports GSTR data.
    """
    timezone_name = await company_timezone(session, tenant.company_id)
    period_end = to_date or local_today(timezone_name)
    period_start = from_date or period_end.replace(day=1)

    if period_end < period_start:
        raise BusinessRuleError("to_date must be on or after from_date")

    start_dt, end_dt = local_date_bounds_utc(
        period_start, period_end, timezone_name
    )
    sale_at = func.coalesce(Order.invoice_issued_at, Order.closed_at)
    company = await session.get(Company, tenant.company_id)
    selected_branch_id = _selected_branch_id(tenant)
    branches = (
        await session.execute(
            select(Branch).where(
                Branch.company_id == tenant.company_id,
                Branch.id == selected_branch_id,
                Branch.deleted_at.is_(None),
            )
        )
    ).scalars().all()
    branch_state = {b.id: (b.state_code or "32") for b in branches}

    order_rows = (
        await session.execute(
            select(Order).where(
                Order.company_id == tenant.company_id,
                Order.branch_id == selected_branch_id,
                sale_at >= start_dt,
                sale_at < end_dt,
                Order.status.in_(("paid", "refunded")),
            )
        )
    ).scalars().all()
    checked_orders = len(order_rows)
    order_ids = [o.id for o in order_rows]
    line_rows = []
    if order_ids:
        line_rows = (
            await session.execute(
                select(
                    OrderLine,
                    Order.delivery_via,
                    OrderLine.menu_item_type_snapshot,
                )
                .join(Order, Order.id == OrderLine.order_id)
                .where(
                    OrderLine.order_id.in_(order_ids),
                    OrderLine.voided_at.is_(None),
                )
            )
        ).all()

    line_sum_by_order: dict[UUID, int] = {}
    taxable_minor = 0
    gst_collected_minor = 0
    aggregator_delivery_minor = 0
    event_ticket_revenue_minor = 0
    checked_order_lines = 0
    for line, delivery_via, item_type in line_rows:
        checked_order_lines += 1
        line_sum_by_order[line.order_id] = (
            line_sum_by_order.get(line.order_id, 0) + int(line.line_total_minor or 0)
        )
        if _is_aggregator(delivery_via):
            aggregator_delivery_minor += int(line.line_total_minor or 0)
        else:
            taxable_minor += int(line.taxable_value_minor or 0)
            gst_collected_minor += (
                int(line.cgst_minor or 0)
                + int(line.sgst_minor or 0)
                + int(line.igst_minor or 0)
                + int(line.cess_minor or 0)
            )
        if item_type == "event":
            # Only a paid POS order is financial evidence for an event sale.
            event_ticket_revenue_minor += int(line.line_total_minor or 0)

    # A historical unlinked ticket remains an operational attendance record,
    # but it has no POS order/payment/invoice evidence and therefore cannot be
    # included in revenue or GST. Count it solely for the critical data-quality
    # issue below.
    unlinked_event_tickets = int(
        (
            await session.execute(
                select(func.count(EventTicket.id))
                .join(Event, Event.id == EventTicket.event_id)
                .where(
                    Event.company_id == tenant.company_id,
                    Event.branch_id == selected_branch_id,
                    EventTicket.order_id.is_(None),
                    EventTicket.created_at >= start_dt,
                    EventTicket.created_at < end_dt,
                    EventTicket.status.in_(("sold", "checked_in")),
                )
            )
        ).scalar_one()
        or 0
    )
    issues: list[TaxComplianceIssueDTO] = []
    gst_registered = _registered_for_gst(company)
    gstin = (company.gstin or "").strip().upper() if company and company.gstin else None

    if gst_registered and not gstin:
        _issue(
            issues,
            severity="critical",
            area="Company setup",
            title="GSTIN missing",
            detail="Company is configured as GST registered, but GSTIN is blank.",
            action="Add the correct GSTIN in Settings before issuing GST tax invoices.",
            count=1,
        )
    if gstin and not _GSTIN_RE.match(gstin):
        _issue(
            issues,
            severity="critical",
            area="Company setup",
            title="GSTIN format looks invalid",
            detail="GSTIN must be 15 characters: state code + PAN + entity + Z + checksum.",
            action="Verify the GSTIN from the GST certificate and correct Settings.",
            count=1,
        )
    if company and company.pan and not _PAN_RE.match(company.pan.strip().upper()):
        _issue(
            issues,
            severity="warning",
            area="Company setup",
            title="PAN format looks invalid",
            detail="PAN should be 10 characters in the standard Indian format.",
            action="Correct the PAN in Settings so GSTIN/PAN records match.",
            count=1,
        )
    if company and ((company.gst_registration_type == "composition") != bool(company.is_composition)):
        _issue(
            issues,
            severity="critical",
            area="Company setup",
            title="Composition flags disagree",
            detail="gst_registration_type and is_composition do not match.",
            action="Use either regular GST or composition consistently before billing.",
            count=1,
        )

    bad_state_count = sum(
        1 for b in branches if not b.state_code or b.state_code == "KL" or not _STATE_CODE_RE.match(b.state_code)
    )
    _issue(
        issues,
        severity="critical",
        area="Branch setup",
        title="Branch GST state code missing or invalid",
        detail="Kerala GST state code is 32. Text like KL is not valid for GST place-of-supply.",
        action="Set every Kerala branch state_code to 32 in Settings.",
        count=bad_state_count,
    )
    missing_fssai_count = sum(1 for b in branches if not b.fssai_license_no)
    _issue(
        issues,
        severity="warning",
        area="Branch setup",
        title="FSSAI licence missing on branch",
        detail="Food bills should carry the branch FSSAI licence number.",
        action="Add the licence number once issued; keep draft bills clearly internal before that.",
        count=missing_fssai_count,
    )

    menu_items = (
        await session.execute(
            select(MenuItem).where(
                MenuItem.company_id == tenant.company_id,
                MenuItem.deleted_at.is_(None),
            )
        )
    ).scalars().all()
    cafe_nonstandard = sum(
        1
        for item in menu_items
        if item.type in {"food", "drink", "dessert"} and Decimal(str(item.tax_rate or 0)) != Decimal("0.05")
    )
    _issue(
        issues,
        severity="warning",
        area="Menu tax",
        title="Cafe item tax rate needs review",
        detail="Food, drinks and desserts sold as restaurant service are generally 5% GST without ITC.",
        action="Review non-5% cafe items with the accountant, especially packaged/aerated resale items.",
        count=cafe_nonstandard,
    )
    service_bad_rate = sum(
        1
        for item in menu_items
        if item.type in {"gaming", "hookah", "streaming", "event"} and Decimal(str(item.tax_rate or 0)) != Decimal("0.18")
    )
    _issue(
        issues,
        severity="critical",
        area="Menu tax",
        title="Gaming/hookah/streaming/event item tax is not 18%",
        detail="Recreation, shisha, streaming and event service items are expected at 18% GST in this ERP setup.",
        action="Correct the rate or document the accountant-approved exception.",
        count=service_bad_rate,
    )
    missing_code_count = sum(1 for item in menu_items if not item.hsn_code)
    _issue(
        issues,
        severity="warning",
        area="Menu tax",
        title="HSN/SAC code missing on menu item",
        detail="Missing classification makes invoice review and GSTR preparation weaker.",
        action="Set SAC 996331 for restaurant service items and SAC 999692 for gaming/event items unless your accountant says otherwise.",
        count=missing_code_count,
    )

    component_mismatch = 0
    balance_mismatch = 0
    aggregator_taxed = 0
    regular_zero_tax = 0
    interstate_without_igst = 0
    invoice_missing = 0
    invoice_too_long = 0
    composition_taxed = 0
    for order in order_rows:
        components = (
            int(order.cgst_minor or 0)
            + int(order.sgst_minor or 0)
            + int(order.igst_minor or 0)
            + int(order.cess_minor or 0)
        )
        if int(order.tax_minor or 0) != components:
            component_mismatch += 1
        line_sum = line_sum_by_order.get(order.id, 0)
        expected_total = (
            line_sum
            + int(order.round_off_minor or 0)
            + int(order.tip_minor or 0)
            - int(order.manual_discount_minor or 0)
            - int(order.points_redeemed_minor or 0)
        )
        if expected_total != int(order.total_minor or 0):
            balance_mismatch += 1
        if _is_aggregator(order.delivery_via) and int(order.tax_minor or 0) != 0:
            aggregator_taxed += 1
        if (
            gst_registered
            and not (company and company.is_composition)
            and not _is_aggregator(order.delivery_via)
            and int(order.tax_minor or 0) == 0
            and line_sum > 0
        ):
            regular_zero_tax += 1
        if company and company.is_composition and int(order.tax_minor or 0) > 0:
            composition_taxed += 1
        expected_state = branch_state.get(order.branch_id, "32")
        pos_state = order.place_of_supply_state_code or expected_state
        if pos_state != expected_state and int(order.igst_minor or 0) == 0:
            interstate_without_igst += 1
        if not order.invoice_no:
            invoice_missing += 1
        elif len(order.invoice_no) > 16:
            invoice_too_long += 1

    _issue(
        issues,
        severity="critical",
        area="Order tax",
        title="Order tax component mismatch",
        detail="tax_minor must equal CGST + SGST + IGST + Cess for every paid order.",
        action="Do not file the period until these orders are corrected or reversed.",
        count=component_mismatch,
    )
    _issue(
        issues,
        severity="critical",
        area="Order totals",
        title="Paid order total does not balance",
        detail="Sum of lines + round-off + tips must equal the invoice total.",
        action="Investigate these invoices before closing the day.",
        count=balance_mismatch,
    )
    _issue(
        issues,
        severity="critical",
        area="Delivery tax",
        title="Aggregator delivery was charged D Company GST",
        detail="For restaurant supplies through notified e-commerce operators under section 9(5), the ECO pays GST.",
        action="Mark the order delivery_via correctly and issue correction notes if required.",
        count=aggregator_taxed,
    )
    _issue(
        issues,
        severity="critical",
        area="Order tax",
        title="Regular GST order has zero tax",
        detail="A regular GST restaurant invoice should not have zero tax unless it is exempt, composition, or ECO section 9(5).",
        action="Review zero-tax invoices before filing GSTR-1/3B.",
        count=regular_zero_tax,
    )
    _issue(
        issues,
        severity="critical",
        area="Composition",
        title="Composition bill has tax charged",
        detail="Composition taxpayers issue Bill of Supply and do not show GST charged to customers.",
        action="Switch company settings or correct affected invoices before billing customers.",
        count=composition_taxed,
    )
    _issue(
        issues,
        severity="critical",
        area="Place of supply",
        title="Inter-state order did not use IGST",
        detail="When place of supply differs from branch state, tax should move from CGST/SGST to IGST.",
        action="Review delivery place-of-supply and customer state codes.",
        count=interstate_without_igst,
    )
    _issue(
        issues,
        severity="critical",
        area="Invoice numbering",
        title="Paid order missing invoice number",
        detail="Every paid sale must retain a sequential invoice number.",
        action="Investigate invoice counter and do not delete/overwrite paid invoices.",
        count=invoice_missing,
    )
    _issue(
        issues,
        severity="warning",
        area="Invoice numbering",
        title="Invoice number exceeds 16 characters",
        detail="GST invoice serial number should not exceed 16 characters.",
        action="Shorten branch code or invoice prefix before issuing more invoices.",
        count=invoice_too_long,
    )
    _issue(
        issues,
        severity="critical",
        area="Event tickets",
        title="Historical event tickets have no verified POS sale",
        detail=(
            "These tickets are excluded from P&L, GST, and the ledger because "
            "they have no linked paid order, payment, shift, or invoice."
        ),
        action=(
            "Reconcile each ticket to documented payment and a valid POS sale, "
            "or document it as complimentary/cancelled before filing accounts."
        ),
        count=unlinked_event_tickets,
    )

    if not issues:
        _issue(
            issues,
            severity="info",
            area="GST health",
            title="No GST data issues found",
            detail="The automated checks found no configuration or order-tax problems for this period.",
            action="Still have the accountant verify classification and filing before submission.",
        )

    return TaxComplianceDTO(
        branch_id=selected_branch_id,
        period_start=period_start,
        period_end=period_end,
        company_gst_registered=gst_registered,
        gstin=gstin,
        checked_orders=checked_orders,
        checked_order_lines=checked_order_lines,
        taxable_minor=taxable_minor,
        gst_collected_minor=gst_collected_minor,
        aggregator_delivery_minor=aggregator_delivery_minor,
        event_ticket_revenue_minor=event_ticket_revenue_minor,
        critical_count=sum(1 for i in issues if i.severity == "critical"),
        warning_count=sum(1 for i in issues if i.severity == "warning"),
        info_count=sum(1 for i in issues if i.severity == "info"),
        issues=issues,
    )


# ===========================================================================
# GSTR exports (accountant-review CSVs for gst.gov.in preparation)
# ===========================================================================
def _csv_response(rows: list[list], filename: str) -> StreamingResponse:
    buf = io.StringIO()
    w = csv.writer(buf)
    for r in rows:
        w.writerow(r)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _add_tax_bucket(
    by_rate: dict[float, dict[str, int]],
    *,
    rate: float,
    taxable: int,
    cgst: int,
    sgst: int,
    igst: int,
    cess: int = 0,
) -> None:
    slot = by_rate.setdefault(
        rate,
        {"taxable": 0, "cgst": 0, "sgst": 0, "igst": 0, "cess": 0},
    )
    slot["taxable"] += taxable
    slot["cgst"] += cgst
    slot["sgst"] += sgst
    slot["igst"] += igst
    slot["cess"] += cess


async def _no_value_tax_adjustments(session, *, company_id, branch_id, start_at, end_at):
    """Zero-tax correction slice only; no credit note or portal filing is implied."""
    corrections = await period_corrections(
        session, company_id=company_id, branch_id=branch_id, start_at=start_at, end_at=end_at,
        include_source=True,
    )
    normal: dict[float, int] = {}
    eco: dict[float, int] = {}
    review_rows = []
    for correction in corrections:
        via = correction.source_snapshot["order"].get("delivery_via")
        by_rate = eco if via not in (None, "inhouse") else normal
        for line in correction.source_snapshot["lines"]:
            # Match the issued line rate bucket, including GST-off documents
            # that retain a configured rate while every charged tax is zero.
            rate = float(Decimal(str(line.get("tax_rate") or 0)))
            by_rate[rate] = by_rate.get(rate, 0) + int(line["taxable_value_minor"])
        review_rows.append([
            "No-value correction — accountant review; no payout or portal filing",
            correction.invoice_no, correction.accounting_at.isoformat(),
            f"{-Decimal(correction.amount_minor) / Decimal(100):.2f}", "0.00",
        ])
    return normal, eco, review_rows


def _allocated_component(component: int, cumulative: int, total: int) -> int:
    """Allocate a refund component cumulatively without final rounding drift."""
    if component <= 0 or cumulative <= 0 or total <= 0:
        return 0
    return int(
        (Decimal(component) * Decimal(min(cumulative, total)) / Decimal(total)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )


async def _refund_adjustments_by_rate(
    session: SessionDep,
    *,
    company_id: UUID,
    start_at: datetime,
    end_exclusive: datetime,
    eco: bool,
    branch_id: UUID | None = None,
) -> dict[float, dict[str, int]]:
    """Return positive tax/value amounts to subtract for refunds in the period."""
    delivery_filter = (
        (Order.delivery_via.isnot(None), Order.delivery_via != "inhouse")
        if eco
        else (or_(Order.delivery_via.is_(None), Order.delivery_via == "inhouse"),)
    )
    refund_at = func.coalesce(Refund.settled_at, Refund.created_at)
    refund_rows = (
        await session.execute(
            select(Refund, Order)
            .join(Order, Order.id == Refund.order_id)
            .where(
                Order.company_id == company_id,
                *((Order.branch_id == branch_id,) if branch_id is not None else ()),
                refund_at < end_exclusive,
                *delivery_filter,
            )
            .order_by(Refund.order_id, refund_at, Refund.id)
        )
    ).all()
    order_ids = {order.id for _, order in refund_rows}
    if not order_ids:
        return {}

    line_rows = (
        await session.execute(
            select(OrderLine).where(
                OrderLine.order_id.in_(order_ids),
                OrderLine.voided_at.is_(None),
            )
        )
    ).scalars().all()
    components: dict[UUID, dict[float, dict[str, int]]] = {}
    for line in line_rows:
        by_rate = components.setdefault(line.order_id, {})
        rate = float(line.tax_rate or 0)
        slot = by_rate.setdefault(
            rate,
            {"taxable": 0, "cgst": 0, "sgst": 0, "igst": 0, "cess": 0},
        )
        slot["taxable"] += int(
            line.line_total_minor if eco else line.taxable_value_minor or 0
        )
        if not eco:
            slot["cgst"] += int(line.cgst_minor or 0)
            slot["sgst"] += int(line.sgst_minor or 0)
            slot["igst"] += int(line.igst_minor or 0)
            slot["cess"] += int(line.cess_minor or 0)

    adjustments: dict[float, dict[str, int]] = {}
    running: dict[UUID, int] = {}
    for refund, order in refund_rows:
        before = running.get(order.id, 0)
        after = before + int(refund.amount_minor or 0)
        running[order.id] = after
        if (getattr(refund, "settled_at", None) or refund.created_at) < start_at:
            continue
        # order.total_minor includes any tip folded on at payment time;
        # a tip is never part of the taxable bill, so proportioning
        # against the tip-inclusive total would understate the tax
        # reversal on any refund of a tipped order.
        total = int(order.total_minor or 0) - int(order.tip_minor or 0)
        for rate, values in components.get(order.id, {}).items():
            slot = adjustments.setdefault(
                rate,
                {"taxable": 0, "cgst": 0, "sgst": 0, "igst": 0, "cess": 0},
            )
            for component, amount in values.items():
                slot[component] += _allocated_component(
                    amount, after, total
                ) - _allocated_component(amount, before, total)
    return adjustments


@router.get("/gstr1.csv")
async def gstr1_csv(
    yyyy_mm: str,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("analytics.export")),
):
    """GSTR-1 B2C-Small summary export for accountant review.

    Output follows B2CS-style columns for typical café sales, but the GST
    portal layout should still be verified before filing.
    Two-column intra-state vs inter-state split per GST rate slab.

    Format per row:
      Type, Place of Supply, Rate, Taxable Value, IGST, CGST, SGST, Cess
    """
    start, end = month_range(yyyy_mm)
    timezone_name = await company_timezone(session, tenant.company_id)
    start_dt, end_dt = local_date_bounds_utc(start, end, timezone_name)
    sale_at = func.coalesce(Order.invoice_issued_at, Order.closed_at)

    company = await session.get(Company, tenant.company_id)
    selected_branch_id = _selected_branch_id(tenant)
    branch = (
        await session.execute(
            select(Branch).where(
                Branch.company_id == tenant.company_id,
                Branch.id == selected_branch_id,
            )
        )
    ).scalar_one_or_none()
    state_name = "Kerala"  # display label
    pos_code = (branch.state_code if branch else "32") or "32"  # 32 = Kerala

    # Group normal D Company taxable order lines by tax_rate; aggregator
    # section 9(5) delivery is exported separately because ECO pays GST.
    rows = (
        await session.execute(
            select(
                OrderLine.tax_rate,
                OrderLine.taxable_value_minor,
                OrderLine.cgst_minor,
                OrderLine.sgst_minor,
                OrderLine.igst_minor,
                OrderLine.cess_minor,
            )
            .join(Order, Order.id == OrderLine.order_id)
            .where(
                Order.company_id == tenant.company_id,
                Order.branch_id == selected_branch_id,
                sale_at >= start_dt,
                sale_at < end_dt,
                Order.status.in_(("paid", "refunded")),
                or_(Order.delivery_via.is_(None), Order.delivery_via == "inhouse"),
                OrderLine.voided_at.is_(None),
            )
        )
    ).all()

    by_rate: dict[float, dict[str, int]] = {}
    for r in rows:
        _add_tax_bucket(
            by_rate,
            rate=float(r.tax_rate),
            taxable=int(r.taxable_value_minor or 0),
            cgst=int(r.cgst_minor or 0),
            sgst=int(r.sgst_minor or 0),
            igst=int(r.igst_minor or 0),
            cess=int(r.cess_minor or 0),
        )

    refund_adjustments = await _refund_adjustments_by_rate(
        session,
        company_id=tenant.company_id,
        branch_id=selected_branch_id,
        start_at=start_dt,
        end_exclusive=end_dt,
        eco=False,
    )
    for rate, vals in refund_adjustments.items():
        _add_tax_bucket(
            by_rate,
            rate=rate,
            taxable=-vals["taxable"],
            cgst=-vals["cgst"],
            sgst=-vals["sgst"],
            igst=-vals["igst"],
            cess=-vals["cess"],
        )

    eco_rows = (
        await session.execute(
            select(
                OrderLine.tax_rate,
                func.coalesce(func.sum(OrderLine.line_total_minor), 0).label("value"),
            )
            .join(Order, Order.id == OrderLine.order_id)
            .where(
                Order.company_id == tenant.company_id,
                Order.branch_id == selected_branch_id,
                sale_at >= start_dt,
                sale_at < end_dt,
                Order.status.in_(("paid", "refunded")),
                Order.delivery_via.isnot(None),
                Order.delivery_via != "inhouse",
                OrderLine.voided_at.is_(None),
            )
            .group_by(OrderLine.tax_rate)
        )
    ).all()
    eco_by_rate = {
        float(row.tax_rate): int(row.value or 0) for row in eco_rows
    }
    eco_refund_adjustments = await _refund_adjustments_by_rate(
        session,
        company_id=tenant.company_id,
        branch_id=selected_branch_id,
        start_at=start_dt,
        end_exclusive=end_dt,
        eco=True,
    )
    for rate, vals in eco_refund_adjustments.items():
        eco_by_rate[rate] = eco_by_rate.get(rate, 0) - vals["taxable"]

    no_value_normal, no_value_eco, correction_review_rows = await _no_value_tax_adjustments(
        session, company_id=tenant.company_id, branch_id=selected_branch_id,
        start_at=start_dt, end_at=end_dt,
    )
    for rate, amount in no_value_normal.items():
        _add_tax_bucket(by_rate, rate=rate, taxable=-amount, cgst=0, sgst=0, igst=0)
    for rate, amount in no_value_eco.items():
        eco_by_rate[rate] = eco_by_rate.get(rate, 0) - amount

    out: list[list] = [
        ["GSTR-1 B2C-Small Summary — accountant review"],
        ["Company", company.name if company else "D Company"],
        ["GSTIN", (company.gstin if company else "") or ""],
        ["Period", yyyy_mm, "—", f"{start.isoformat()} to {end.isoformat()}"],
        ["Note", "Verify portal table mapping before filing. ECO section 9(5) supplies are separated below."],
        [],
        ["Normal outward taxable supplies"],
        ["Type", "Place of Supply", "Rate %", "Taxable Value",
         "IGST", "CGST", "SGST", "Cess"],
    ]
    for rate, vals in sorted(by_rate.items()):
        if not any(vals.values()):
            continue
        out.append([
            "OE",  # B2CS Others
            f"{pos_code}-{state_name}",
            f"{rate * 100:.2f}",
            f"{vals['taxable'] / 100:.2f}",
            f"{vals['igst'] / 100:.2f}",
            f"{vals['cgst'] / 100:.2f}",
            f"{vals['sgst'] / 100:.2f}",
            f"{vals['cess'] / 100:.2f}",
        ])
    if any(eco_by_rate.values()):
        out.extend([
            [],
            ["Restaurant services through ECO under CGST section 9(5)"],
            ["Delivery platform", "Place of Supply", "Rate %", "Supply Value", "D Company GST"],
        ])
        for rate, value in sorted(eco_by_rate.items()):
            if not value:
                continue
            out.append([
                "ECO",
                f"{pos_code}-{state_name}",
                f"{rate * 100:.2f}",
                f"{value / 100:.2f}",
                "0.00",
            ])
    if correction_review_rows:
        out.extend([[], ["Receipt corrections — original invoices retained; accountant review"]])
        out.extend(correction_review_rows)
    return _csv_response(out, filename=f"GSTR1-{yyyy_mm}.csv")


@router.get("/gstr3b.csv")
async def gstr3b_csv(
    yyyy_mm: str,
    session: SessionDep,
    tenant: TenantContext = Depends(requires("analytics.export")),
):
    """GSTR-3B summary for accountant review — outward taxable supplies.

    Single-page summary: taxable + GST collected, with ECO section 9(5)
    restaurant delivery separated because the platform pays GST.
    """
    start, end = month_range(yyyy_mm)
    timezone_name = await company_timezone(session, tenant.company_id)
    start_dt, end_dt = local_date_bounds_utc(start, end, timezone_name)
    sale_at = func.coalesce(Order.invoice_issued_at, Order.closed_at)
    agg = ReportsAggregator(session)
    selected_branch_id = _selected_branch_id(tenant)
    rep = await agg.aggregate_monthly(
        company_id=tenant.company_id,
        branch_id=selected_branch_id,
        yyyy_mm=yyyy_mm,
    )
    company = await session.get(Company, tenant.company_id)

    normal_taxable_minor = int(
        (
            await session.execute(
                select(func.coalesce(func.sum(OrderLine.taxable_value_minor), 0))
                .join(Order, Order.id == OrderLine.order_id)
                .where(
                    Order.company_id == tenant.company_id,
                    Order.branch_id == selected_branch_id,
                    sale_at >= start_dt,
                    sale_at < end_dt,
                    Order.status.in_(("paid", "refunded")),
                    or_(Order.delivery_via.is_(None), Order.delivery_via == "inhouse"),
                    OrderLine.voided_at.is_(None),
                )
            )
        ).scalar_one()
        or 0
    )
    normal_refund_adjustments = await _refund_adjustments_by_rate(
        session,
        company_id=tenant.company_id,
        branch_id=selected_branch_id,
        start_at=start_dt,
        end_exclusive=end_dt,
        eco=False,
    )
    normal_taxable_minor -= sum(
        values["taxable"] for values in normal_refund_adjustments.values()
    )
    eco_supply_minor = int(
        (
            await session.execute(
                select(func.coalesce(func.sum(OrderLine.line_total_minor), 0))
                .join(Order, Order.id == OrderLine.order_id)
                .where(
                    Order.company_id == tenant.company_id,
                    Order.branch_id == selected_branch_id,
                    sale_at >= start_dt,
                    sale_at < end_dt,
                    Order.status.in_(("paid", "refunded")),
                    Order.delivery_via.isnot(None),
                    Order.delivery_via != "inhouse",
                    OrderLine.voided_at.is_(None),
                )
            )
        ).scalar_one()
        or 0
    )
    eco_refund_adjustments = await _refund_adjustments_by_rate(
        session,
        company_id=tenant.company_id,
        branch_id=selected_branch_id,
        start_at=start_dt,
        end_exclusive=end_dt,
        eco=True,
    )
    eco_supply_minor -= sum(
        values["taxable"] for values in eco_refund_adjustments.values()
    )
    no_value_normal, no_value_eco, correction_review_rows = await _no_value_tax_adjustments(
        session, company_id=tenant.company_id, branch_id=selected_branch_id,
        start_at=start_dt, end_at=end_dt,
    )
    normal_taxable_minor -= sum(no_value_normal.values())
    eco_supply_minor -= sum(no_value_eco.values())
    rows: list[list] = [
        ["GSTR-3B Summary — accountant review"],
        ["Company", company.name if company else "D Company"],
        ["GSTIN", (company.gstin if company else "") or ""],
        ["Period", yyyy_mm],
        ["Note", "Verify GST portal table mapping before filing."],
        [],
        ["Table 3.1 — Outward taxable supplies"],
        ["", "Total taxable value", "IGST", "CGST", "SGST", "Cess"],
        [
            "Outward taxable supplies (other than zero-rated)",
            f"{normal_taxable_minor / 100:.2f}",
            f"{rep.tax_collected.igst_minor / 100:.2f}",
            f"{rep.tax_collected.cgst_minor / 100:.2f}",
            f"{rep.tax_collected.sgst_minor / 100:.2f}",
            f"{rep.tax_collected.cess_minor / 100:.2f}",
        ],
        [],
        ["ECO section 9(5) restaurant delivery — tax payable by platform"],
        [
            "Supply value routed through ECO",
            f"{eco_supply_minor / 100:.2f}",
        ],
        [],
        ["Net GST payable",
         f"{rep.tax_collected.total_minor / 100:.2f}"],
    ]
    if correction_review_rows:
        rows.extend([[], ["Receipt corrections — original invoices retained; accountant review"]])
        rows.extend(correction_review_rows)
    return _csv_response(rows, filename=f"GSTR3B-{yyyy_mm}.csv")
