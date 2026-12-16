"""Exercise the actual protected activation transaction on an isolated migrated DB."""

from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.v1.client_updates import router as release_router
from app.core import db
from app.core.config import get_settings
from app.models import AuditLog, ClientInstallation
from app.services.client_updates import build91_admission as admission
from tests.integration.test_cafe_workflow_migration import _disposable_database, _run_alembic
from tests.integration.test_client_update_runtime import (
    _headers,
    _heartbeat,
    _release,
    _second_tenant,
)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_build91_owner_activation_locks_operational_state_and_preserves_two_items(
    client, monkeypatch
):
    with _disposable_database("erp_release91_activation") as url:
        migrated = _run_alembic(url, "upgrade", "head")
        assert migrated.returncode == 0, migrated.stdout + migrated.stderr
        engine = create_async_engine(db._async_url(url))
        sessions = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
        monkeypatch.setattr(db, "AsyncSessionLocal", sessions)
        try:
            async with sessions() as session:
                company, branch, terminal, owner = await _second_tenant(session)
                shop = {"company": company, "branch": branch, "terminal": terminal, "owner": owner}
                release = _release(version_code=91, version_name="3.1.94")
                session.add(release)
                await session.commit()
                endpoint = f"/api/v1/client-updates/android/releases/{release.id}/activate"
                headers = _headers(shop, roles=["super_owner"], audit_access=True) | {
                    "X-Client-Version-Code": "90"
                }
                monkeypatch.setattr(
                    get_settings(),
                    "android_release_controller_bindings",
                    f"{company.id}:{owner.id}",
                )

                async def external_verification(*_args, **_kwargs):
                    return None

                for name in (
                    "verify_public_apk",
                    "verify_runtime_parity",
                    "record_verified_runtime_parity_for_public_offer",
                ):
                    monkeypatch.setattr(release_router, name, external_verification)
                installation = uuid4()
                payload = _heartbeat(installation) | {"version_code": 90, "version_name": "3.1.84"}
                beat = await client.post(
                    "/api/v1/client-installations/heartbeat", json=payload, headers=headers
                )
                assert beat.status_code == 200, beat.text
                missing = await client.post(endpoint, headers=headers)
                assert missing.status_code == 409, missing.text
                receipt = {
                    "company_id": str(company.id),
                    "terminal_id": str(terminal.id),
                    "installation_id": str(installation),
                    "registry_sha256": release.manifest_sha256,
                    "evidence_sha256": "e" * 64,
                }
                for name in ("tablet", "fleet", "business"):
                    query = (admission.RESOURCE / (name + ".sql")).read_text()
                    row = (
                        await session.execute(text(query), {"installation_id": str(installation)})
                    ).scalar_one()
                    row.pop("observed_at", None)
                    receipt[name + "_sha256"] = admission.state_digest(row)
                await admission.seal(session, release, receipt)
                await session.commit()
                async with sessions() as writer:
                    await writer.execute(text("LOCK TABLE shifts IN ROW EXCLUSIVE MODE"))
                    busy = await client.post(endpoint, headers=headers)
                    assert busy.status_code == 409, busy.text
                    assert "being updated" in busy.text
                # Change actual queue telemetry and prove the old staged snapshot fails.
                changed = await client.post(
                    "/api/v1/client-installations/heartbeat",
                    json=payload | {"pending_outbox_count": 1},
                    headers=headers,
                )
                assert changed.status_code == 200, changed.text
                refused = await client.post(endpoint, headers=headers)
                assert refused.status_code == 409
                assert "evidence changed" in refused.text
                await session.refresh(release)
                assert release.status == "staged"
                restored = await client.post(
                    "/api/v1/client-installations/heartbeat", json=payload, headers=headers
                )
                assert restored.status_code == 200, restored.text
                for name in ("tablet", "fleet"):
                    row = (
                        await session.execute(
                            text((admission.RESOURCE / (name + ".sql")).read_text()),
                            {"installation_id": str(installation)},
                        )
                    ).scalar_one()
                    row.pop("observed_at", None)
                    receipt[name + "_sha256"] = admission.state_digest(row)
                await admission.seal(session, release, receipt)
                await session.commit()
                result = await client.post(endpoint, headers=headers)
                assert result.status_code == 200, result.text
                assert result.json()["status"] == "active"
                reported = await session.scalar(
                    select(ClientInstallation.pending_outbox_count).where(
                        ClientInstallation.installation_id == installation
                    )
                )
                assert reported == 2
                events = (
                    await session.scalars(
                        select(AuditLog).where(
                            AuditLog.entity_id == str(release.id),
                            AuditLog.action == "android_release_activate",
                        )
                    )
                ).all()
                assert len(events) == 1
                assert events[0].actor_user_id == owner.id
        finally:
            await engine.dispose()
