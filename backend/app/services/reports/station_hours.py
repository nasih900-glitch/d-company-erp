"""Verified physical-station play time from completed sessions and retained transfers."""

from __future__ import annotations

from contextlib import aclosing
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from sqlalchemy import String, and_, cast, func, or_, select
from sqlalchemy.dialects.postgresql import JSONB, aggregate_order_by

from app.core.errors import NotFoundError
from app.models import AuditLog, GamingSession, Station
from app.services.audit.events import GAMING_STATION_TRANSFER_ACTION
from app.services.gaming.pause_clock import duration_ms
from app.services.gaming.station_service import latest_station_service

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class StationHoursRow:
    station_id: UUID
    station_code: str
    station_name: str
    verified_play_ms: int = 0
    verified_sessions_count: int = 0


@dataclass(frozen=True)
class StationHours:
    stations: list[StationHoursRow]
    verified_play_ms: int
    verified_sessions_count: int
    unallocated_sessions_count: int


def _station_play(
    *,
    start_at: datetime,
    end_at: datetime,
    paused_at: datetime | None,
    paused_duration_ms: int,
    current_station_id: UUID,
    history: list[list[Any]],
    known_stations: dict[str, StationHoursRow],
) -> dict[str, int] | None:
    elapsed_ms = duration_ms(end_at - start_at)
    if end_at < start_at or paused_at is not None or not 0 <= paused_duration_ms <= elapsed_ms:
        return None
    play_ms = elapsed_ms - paused_duration_ms
    creates = [row for row in history if row[0] == "create"]
    if len(creates) != 1:
        return None
    _, _, initial_station, recorded_start, _ = creates[0]
    if initial_station not in known_stations or not isinstance(recorded_start, str):
        return None
    try:
        if datetime.fromisoformat(recorded_start) != start_at:
            return None
    except ValueError:
        return None

    # The generic updates witness every station_id change, including a return
    # to the original station. A historic move without a clock stays unresolved.
    changes = [(row[1], row[2]) for row in history if row[0] == "update"]
    transfers = [row for row in history if row[0] == GAMING_STATION_TRANSFER_ACTION]
    if changes != [(row[1], row[2]) for row in transfers]:
        return None

    allocated: dict[str, int] = {}
    station_id = initial_station
    previous_ms = 0
    for _, source, target, _, at_ms in transfers:
        if (
            source != station_id or target not in known_stations or target == source
            or type(at_ms) is not int or not previous_ms <= at_ms <= play_ms
        ):
            return None
        allocated[source] = allocated.get(source, 0) + at_ms - previous_ms
        station_id, previous_ms = target, at_ms
    if station_id != str(current_station_id):
        return None
    allocated[station_id] = allocated.get(station_id, 0) + play_ms - previous_ms
    return allocated


STATION_HISTORY_LIMIT = 50


@dataclass(frozen=True)
class StationSessionContribution:
    session_id: UUID
    completed_at: datetime
    verified_play_ms: int


@dataclass(frozen=True)
class StationServiceHours:
    serviced_at: datetime | None
    verified_play_ms: int = 0
    boundary_sessions: int = 0
    unverified_branch_sessions: int = 0


async def _station_rows(
    session: AsyncSession, *, company_id: UUID, branch_id: UUID,
) -> dict[str, StationHoursRow]:
    stations = (
        await session.execute(
            select(Station.id, Station.code, Station.name).where(
                Station.company_id == company_id,
                Station.branch_id == branch_id,
            ).order_by(Station.code, Station.id)
        )
    ).all()
    station_hours: dict[str, StationHoursRow] = {}
    for station_id, code, name in stations:
        code = code.strip() or f"Station {station_id.hex[:8]}"
        station_hours[str(station_id)] = StationHoursRow(
            station_id, code, name.strip() or code,
        )

    return station_hours


async def _station_session_allocations(
    session: AsyncSession,
    *,
    company_id: UUID,
    branch_id: UUID,
    start_at: datetime,
    end_at: datetime,
    known_stations: dict[str, StationHoursRow],
    newest_first: bool = False,
) -> AsyncGenerator[tuple[UUID, datetime, datetime, dict[str, int] | None], None]:
    # Read the session and its indexed, tenant-qualified audit evidence in
    # one statement, so they share a snapshot through concurrent transfers.
    history_entry = func.jsonb_build_array(
        AuditLog.action,
        AuditLog.before["station_id"].astext,
        AuditLog.after["station_id"].astext,
        AuditLog.after["start_at"].astext,
        AuditLog.after["play_elapsed_ms"],
    )
    history = (
        select(func.jsonb_agg(aggregate_order_by(history_entry, AuditLog.id), type_=JSONB))
        .where(
            AuditLog.entity_id == cast(GamingSession.id, String),
            AuditLog.company_id == company_id,
            AuditLog.entity_type == "GamingSession",
            or_(
                AuditLog.action.in_(("create", GAMING_STATION_TRANSFER_ACTION)),
                and_(
                    AuditLog.action == "update",
                    or_(
                        AuditLog.before.has_key("station_id"),
                        AuditLog.after.has_key("station_id"),
                    ),
                ),
            ),
        )
        .correlate(GamingSession)
        .scalar_subquery()
    )
    query = (
        select(
            GamingSession.id, GamingSession.station_id, GamingSession.start_at, GamingSession.end_at,
            GamingSession.paused_at, GamingSession.paused_duration_ms, history.label("history"),
        )
        .join(Station, Station.id == GamingSession.station_id)
        .where(
            GamingSession.company_id == company_id,
            Station.company_id == company_id,
            Station.branch_id == branch_id,
            GamingSession.status == "ended",
            GamingSession.end_at >= start_at,
            GamingSession.end_at < end_at,
        )
        .execution_options(yield_per=256)
    )
    if newest_first:
        query = query.order_by(GamingSession.end_at.desc(), GamingSession.id.desc())
    rows = await session.stream(query)
    try:
        async for row in rows:
            allocated = _station_play(
                start_at=row.start_at,
                end_at=row.end_at,
                paused_at=row.paused_at,
                paused_duration_ms=row.paused_duration_ms,
                current_station_id=row.station_id,
                history=row.history or [],
                known_stations=known_stations,
            )
            yield row.id, row.start_at, row.end_at, allocated
    finally:
        await rows.close()


async def load_station_hours(
    session: AsyncSession,
    *,
    company_id: UUID,
    branch_id: UUID,
    start_at: datetime,
    end_at: datetime,
) -> StationHours:
    stations = await _station_rows(session, company_id=company_id, branch_id=branch_id)
    verified = unallocated = 0
    async with aclosing(_station_session_allocations(
        session, company_id=company_id, branch_id=branch_id, start_at=start_at,
        end_at=end_at, known_stations=stations,
    )) as stream:
        async for _, _, _, allocated in stream:
            if allocated is None:
                unallocated += 1
                continue
            verified += 1
            for station_id, play_ms in allocated.items():
                station = stations[station_id]
                station.verified_play_ms += play_ms
                station.verified_sessions_count += 1

    return StationHours(
        stations=list(stations.values()),
        verified_play_ms=sum(station.verified_play_ms for station in stations.values()),
        verified_sessions_count=verified,
        unallocated_sessions_count=unallocated,
    )



async def load_station_history(
    session: AsyncSession,
    *,
    company_id: UUID,
    branch_id: UUID,
    start_at: datetime,
    end_at: datetime,
    station_id: UUID,
) -> tuple[list[StationSessionContribution], bool]:
    """Most recent verified contributions, including play followed by a transfer."""
    stations = await _station_rows(session, company_id=company_id, branch_id=branch_id)
    key = str(station_id)
    if key not in stations:
        raise NotFoundError("station not found")
    contributions: list[StationSessionContribution] = []
    async with aclosing(_station_session_allocations(
        session, company_id=company_id, branch_id=branch_id, start_at=start_at,
        end_at=end_at, known_stations=stations, newest_first=True,
    )) as stream:
        async for session_id, _, completed_at, allocation in stream:
            if allocation is None or key not in allocation:
                continue
            if len(contributions) == STATION_HISTORY_LIMIT:
                return contributions, True
            contributions.append(StationSessionContribution(
                session_id=session_id,
                completed_at=completed_at,
                verified_play_ms=allocation[key],
            ))
    return contributions, False


async def load_station_service_hours(
    session: AsyncSession,
    *,
    company_id: UUID,
    branch_id: UUID,
    station_id: UUID,
) -> StationServiceHours:
    stations = await _station_rows(session, company_id=company_id, branch_id=branch_id)
    key = str(station_id)
    if key not in stations:
        raise NotFoundError("station not found")
    serviced_at = await latest_station_service(session, company_id, branch_id, station_id)
    if serviced_at is None:
        return StationServiceHours(serviced_at)

    play_ms = boundaries = unverified = 0
    async with aclosing(_station_session_allocations(
        session, company_id=company_id, branch_id=branch_id, start_at=serviced_at,
        end_at=datetime.now(timezone.utc), known_stations=stations,
    )) as stream:
        async for _, started_at, completed_at, allocation in stream:
            if completed_at == serviced_at:
                continue
            if allocation is None:
                # Without a verified chain, a session may have used a different station.
                unverified += 1
            elif key in allocation:
                if started_at < serviced_at:
                    boundaries += 1
                else:
                    play_ms += allocation[key]
    return StationServiceHours(serviced_at, play_ms, boundaries, unverified)
