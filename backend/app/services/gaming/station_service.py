"""Read the retained, branch-scoped station service record."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog
from app.services.audit.events import GAMING_STATION_SERVICE_ACTION

def station_service_events(company_id: UUID, branch_id: UUID, station_id: UUID):
    return select(AuditLog).where(
        AuditLog.company_id == company_id,
        AuditLog.entity_type == "Station",
        AuditLog.entity_id == str(station_id),
        AuditLog.action == GAMING_STATION_SERVICE_ACTION,
        AuditLog.after["branch_id"].astext == str(branch_id),
    )


def recorded_service_at(event: AuditLog) -> datetime:
    return datetime.fromisoformat(event.after["serviced_at"])


async def latest_station_service(
    session: AsyncSession, company_id: UUID, branch_id: UUID, station_id: UUID,
) -> datetime | None:
    event = await session.scalar(
        station_service_events(company_id, branch_id, station_id).order_by(AuditLog.id.desc()).limit(1)
    )
    return recorded_service_at(event) if event is not None else None
