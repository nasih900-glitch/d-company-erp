"""Serialize the Build 91 offer with the reviewed shop state in the activation transaction."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

from app.core.errors import ConflictError
from app.models import AndroidRelease, AuditLog

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

RESOURCE = Path(__file__).with_name("build91_sql")
ACTION = "android_release_admission"
# These relations feed the reviewed business, fleet, or close SELECTs. Acquire
# locks only after network verification; NOWAIT never stalls the till for a lock.
TABLES = (
    "alembic_version",
    "audit_log",
    "client_installations",
    "gaming_sessions",
    "google_sheets_deliveries",
    "membership_payment_request_resolutions",
    "membership_payment_requests",
    "membership_payments",
    "membership_refund_attempt_recoveries",
    "membership_refund_attempt_resolutions",
    "membership_refund_resolutions",
    "membership_refund_settlements",
    "membership_refunds",
    "order_lines",
    "orders",
    "pos_refund_requests",
    "pos_refund_withdrawals",
    "refunds",
    "shift_start_work_receipts",
    "shifts",
)


def state_digest(document: dict) -> str:
    return hashlib.sha256(
        json.dumps(document, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


async def seal(session: AsyncSession, release: AndroidRelease, admission: dict) -> None:
    """Only the internal, verified production stager writes this receipt."""
    if not isinstance(admission, dict) or set(admission) != {
        "company_id",
        "terminal_id",
        "installation_id",
        "tablet_sha256",
        "fleet_sha256",
        "business_sha256",
        "evidence_sha256",
        "registry_sha256",
    }:
        raise ValueError("Build 91 requires its reviewed installation receipt")
    for key in ("company_id", "terminal_id", "installation_id"):
        if str(UUID(admission[key])) != admission[key]:
            raise ValueError("Invalid Build 91 release scope")
    for key in (
        "tablet_sha256",
        "fleet_sha256",
        "business_sha256",
        "evidence_sha256",
        "registry_sha256",
    ):
        value = admission[key]
        if (
            not isinstance(value, str)
            or len(value) != 64
            or any(c not in "0123456789abcdef" for c in value)
        ):
            raise ValueError("Invalid Build 91 receipt digest")
    if admission["registry_sha256"] != release.manifest_sha256:
        raise ValueError("Build 91 receipt identifies a different registry manifest")
    prior = await _receipt(session, release)
    if prior is not None and prior.after == admission:
        return
    stable = ("company_id", "terminal_id", "installation_id", "registry_sha256", "evidence_sha256")
    if prior is not None and any(prior.after[k] != admission[k] for k in stable):
        raise ValueError("Build 91 already has a different authority or installation binding")
    if release.status != "staged":
        raise ValueError("Only a staged release may refresh its reviewed snapshot")

    session.add(
        AuditLog(
            company_id=UUID(admission["company_id"]),
            terminal_id=UUID(admission["terminal_id"]),
            action=ACTION,
            entity_type="AndroidRelease",
            entity_id=str(release.id),
            after=admission,
        )
    )


async def _receipt(session: AsyncSession, release: AndroidRelease) -> AuditLog | None:
    return (
        await session.execute(
            select(AuditLog)
            .where(
                AuditLog.action == ACTION,
                AuditLog.entity_type == "AndroidRelease",
                AuditLog.entity_id == str(release.id),
            )
            .order_by(AuditLog.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()


async def verify_before_activation(
    session: AsyncSession, release: AndroidRelease, company_id: UUID
) -> None:
    receipt = await _receipt(session, release)
    if (
        receipt is None
        or receipt.company_id != company_id
        or receipt.after["registry_sha256"] != release.manifest_sha256
    ):
        raise ConflictError("Build 91 needs the staging receipt for this shop and APK.")
    admission = receipt.after
    # One release controller at a time. The transaction can append its own
    # audit records under SHARE. Other writers either finish first or retry.
    await session.execute(text("SET LOCAL statement_timeout = '5s'"))
    try:
        await session.execute(
            text(
                "LOCK TABLE "
                + ", ".join("public." + name for name in TABLES)
                + " IN SHARE MODE NOWAIT"
            )
        )
    except DBAPIError as exc:
        if getattr(exc.orig, "sqlstate", None) == "55P03":
            raise ConflictError(
                "Shop records are being updated. Retry the offer when the till is idle."
            ) from exc
        raise
    await session.execute(text("SET LOCAL TIME ZONE 'UTC'"))
    await session.execute(text("SET LOCAL bytea_output = 'hex'"))
    for name in ("fleet", "tablet", "business"):
        statement = (RESOURCE / (name + ".sql")).read_text()
        params = {"installation_id": admission["installation_id"]} if name == "tablet" else {}
        result = (await session.execute(text(statement), params)).scalar_one_or_none()
        if not isinstance(result, dict):
            raise ConflictError("Build 91 cannot verify the selected shop tablet.")
        if name == "business" and (
            result.get("schema_version") != 1
            or any(
                type(value) is not int or value != 0
                for key, value in result.items()
                if key != "schema_version"
            )
        ):
            raise ConflictError("Shop work is in progress. Retry the offer after the shift closes.")
        if name == "tablet":
            result.pop("observed_at", None)
        if state_digest(result) != admission[name + "_sha256"]:
            raise ConflictError(
                "Shop activity or tablet evidence changed. Refresh the Build 91 offer checks."
            )
