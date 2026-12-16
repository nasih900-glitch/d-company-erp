import copy
from datetime import UTC, datetime
import hashlib
import io
import json
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace
import subprocess

import pytest


SCRIPTS = Path(__file__).resolve().parents[1] / "infra/scripts"
READINESS = run_path(str(SCRIPTS / "verify-build72-readiness.py"))
QUIESCENCE = run_path(str(SCRIPTS / "verify-production-business-quiescence.py"))
UPGRADE_RUNTIME = run_path(str(SCRIPTS / "verify-build72-upgrade-runtime.py"))
NOW = datetime(2026, 11, 17, 10, 30, tzinfo=UTC)
REVIEWED_SOURCE = "a" * 64
CANDIDATE = "b" * 40
TABLET = "11111111-1111-4111-8111-111111111111"


def opaque_row(number: int, version: str, version_code: int, pending: int) -> dict:
    row = {
        "row_id": f"00000000-0000-4000-8000-{number:012}",
        "installation_id": f"22222222-2222-4222-8222-{number:012}",
        "company_id": "33333333-3333-4333-8333-333333333333",
        "terminal_id": None,
        "platform": "android",
        "version_name": version,
        "version_code": version_code,
        "pending_outbox_count": pending,
        "last_successful_sync_at": None,
        "last_seen_at": "2020-01-01T00:00:00.000000Z",
    }
    row["identity_sha256"] = hashlib.sha256("\x1f".join(
        str(row[key]) if row[key] is not None else "" for key in (
            "row_id", "installation_id", "company_id", "terminal_id", "platform",
            "version_name", "version_code", "pending_outbox_count", "last_seen_at",
        )
    ).encode()).hexdigest()
    return row


@pytest.fixture()
def evidence():
    rows = [opaque_row(1, "3.1.29", 37, 2), opaque_row(2, "3.1.46", 54, 3)]
    fleet = {
        "schema_version": 1,
        "database_revision": "0094",
        "installation_row_count": 4,
        "pending_outbox_count": 5,
        "nonzero_installation_count": 2,
        "all_installations_identity_sha256": "1" * 64,
        "client_installation_guard_trigger_count": 1,
        "client_installation_guard_function_sha256": "2" * 64,
        "client_installation_guard_function_definition_sha256": "3" * 64,
        "client_installation_guard_trigger_definition_sha256": "4" * 64,
        "nonzero_installations_identity_sha256": hashlib.sha256("\n".join(
            row["identity_sha256"] for row in rows
        ).encode()).hexdigest(),
        "nonzero_installations": rows,
    }
    images = {service: f"sha256:{number}" + "0" * 63 for number, service in enumerate(
        sorted(READINESS["SERVICES"])
    )}
    current = {
        "schema_version": 1,
        "source_revision": READINESS["BUILD71"],
        "candidate_revision": CANDIDATE,
        "source_archive_sha256": REVIEWED_SOURCE,
        "captured_at": "2026-11-17T10:29:00Z",
        "image_ids": images,
        "business_quiescence": {"schema_version": 1, **dict.fromkeys(QUIESCENCE["COUNT_FIELDS"], 0)},
        "fleet": {**copy.deepcopy(fleet), "database_revision": "0095", "installation_row_count": 5,
                  "all_installations_identity_sha256": "5" * 64},
        "current_tablet": {
            "installation_id": TABLET, "platform": "android", "version_name": "3.1.64",
            "version_code": 71, "pending_outbox_count": 0, "last_seen_at": "2026-11-17T10:28:30Z",
            "last_successful_sync_at": "2026-11-17T10:28:00Z",
        },
        "redis": {
            "container_id": "c" * 64, "image_id": images["redis"], "acl_sha256": "6" * 64,
            "data_volume": "example_redis_data", "data_mount": "/data", "working_dir": "/data",
            "entrypoint": ["docker-entrypoint.sh"],
            "command": ["redis-server", "--aclfile", "/run/redis-users.acl"],
        },
    }
    records = READINESS["REDIS_REPAIRS"] / "example-evidence"
    delta = ["+lpush", "+llen", "+rpop"]
    active = {
        "active_repair_receipt": str(records / "RESULT.json"),
        "hold": str(records / "CONFIG_RECREATION_HOLD.json"),
        "compose_recreation_requires_reviewed_config_carry_forward": True,
        "no_apk": True, "ordinary_restart_preserves_fix": True,
    }
    result = {
        "all_image_ids_unchanged": True, "db_inventory_unchanged": True,
        "future_compose_recreation_hold": True, "no_apk": True, "no_migration": True,
        "evidence_directory": str(records), "only_functional_change": delta.copy(),
        "restricted_audit_probe": "pass", "same_named_volume": "example_redis_data",
        "schema": "0095", "source_revision": READINESS["BUILD71"], "status": "server_config_repair_pass",
    }
    hold = {
        "functional_delta": delta.copy(), "live_container": "c" * 64, "prior_container": "d" * 64,
        "old_compose_recreation_forbidden": True, "ordinary_restart_preserves_fix": True,
        "reason": "Former Compose startup could replace the reviewed configuration.",
        "source_images_schema_unchanged": True,
    }
    receipt_sha256 = {"active": "7" * 64, "result": "8" * 64, "hold": "9" * 64}
    runtime = {
        "schema_version": 1,
        "source_revision": READINESS["BUILD71"],
        "source_archive_sha256": REVIEWED_SOURCE,
        "image_ids": images.copy(),
        "redis_acl_sha256": "6" * 64,
        "redis_receipt_sha256": receipt_sha256.copy(),
    }
    return current, fleet, (active, result, hold), runtime, receipt_sha256


def verify(evidence) -> None:
    READINESS["verify_evidence"](
        *evidence, candidate_revision=CANDIDATE, installation_id=TABLET, now=NOW,
    )


def test_accepts_exact_opaque_legacy_rows_without_claiming_drain(evidence):
    verify(evidence)
    assert evidence[0]["fleet"]["pending_outbox_count"] == 5


@pytest.mark.parametrize(("location", "value", "reason"), [
    (("candidate_revision",), "f" * 40, "reviewed identity"),
    (("source_archive_sha256",), "f" * 64, "reviewed identity"),
    (("captured_at",), "2026-11-17T10:23:00Z", "evidence is stale"),
    (("image_ids", "backend"), "sha256:" + "f" * 64, "image IDs differ"),
    (("business_quiescence", "open_shifts"), 1, "open_shifts=1"),
    (("fleet", "pending_outbox_count"), 0, "fleet counts"),
    (("fleet", "nonzero_installations", 0, "pending_outbox_count"), 8, "row hash changed"),
    (("fleet", "nonzero_installations_identity_sha256"), "0" * 64, "combined hash"),
    (("fleet", "client_installation_guard_function_definition_sha256"), "0" * 64, "write guard changed"),
    (("current_tablet", "last_successful_sync_at"), None, "canonical UTC timestamp"),
    (("current_tablet", "last_successful_sync_at"), "2026-11-17T09:00:00Z", "heartbeat is stale"),
    (("current_tablet", "pending_outbox_count"), False, "known empty outbox"),
    (("current_tablet", "pending_outbox_count"), 1, "known empty outbox"),
    (("redis", "data_volume"), "different-volume", "retained configuration"),
    (("redis", "data_mount"), "/somewhere-else", "image, volume"),
    (("redis", "acl_sha256"), "f" * 64, "ACL checksum differs"),
    (("redis", "entrypoint"), ["/bin/sh"], "image, volume"),
    (("redis", "container_id"), "e" * 64, "recreation hold differs"),
])
def test_refuses_changed_live_record(evidence, location, value, reason):
    target = evidence[0]
    for key in location[:-1]:
        target = target[key]
    target[location[-1]] = value
    with pytest.raises(ValueError, match=reason):
        verify(evidence)


def test_refuses_changed_legacy_set_even_if_rehashed(evidence):
    current = evidence[0]
    current["fleet"] = {
        **current["fleet"], "pending_outbox_count": 0, "nonzero_installation_count": 0,
        "nonzero_installations": [], "nonzero_installations_identity_sha256": hashlib.sha256(b"").hexdigest(),
    }
    with pytest.raises(ValueError, match="opaque fleet rows"):
        verify(evidence)


def test_refuses_redis_link_outside_config_repair_directory(evidence):
    evidence[2][0]["active_repair_receipt"] = "/tmp/RESULT.json"
    with pytest.raises(ValueError, match="canonical evidence directory"):
        verify(evidence)


def test_refuses_redis_hold_with_wider_acl(evidence):
    evidence[2][2]["functional_delta"].append("+rpush")
    with pytest.raises(ValueError, match="recreation hold differs"):
        verify(evidence)


@pytest.mark.parametrize("receipt", READINESS["REDIS_RECEIPT_KEYS"])
def test_refuses_changed_redis_receipt_bytes(evidence, receipt):
    evidence[4][receipt] = "f" * 64
    with pytest.raises(ValueError, match="receipt checksums differ"):
        verify(evidence)


def test_refuses_same_container_before_and_after_redis_replacement(evidence):
    hold = evidence[2][2]
    hold["prior_container"] = hold["live_container"]
    with pytest.raises(ValueError, match="recreation hold differs"):
        verify(evidence)


def test_refuses_non_absolute_root_evidence_input():
    with pytest.raises(ValueError, match="canonical and absolute"):
        READINESS["read_root_document"](Path("evidence.json"))


@pytest.mark.parametrize("changed", ("DATABASE_URL", "REDIS_URL", "JWT_SECRET"))
def test_refuses_candidate_environment_overrides_of_live_connections(changed):
    live = {"DATABASE_URL": "example-database", "REDIS_URL": "example-redis", "JWT_SECRET": "example-signing-key"}
    running = {"Config": {"Env": [f"{key}={value}" for key, value in live.items()]}}
    candidate = {"services": {"backend": {"environment": live.copy()}}}
    check = UPGRADE_RUNTIME["verify_backend_connections"]
    check(running, candidate)
    candidate["services"]["backend"]["environment"][changed] = "different"
    with pytest.raises(ValueError, match="differs from the running backend"):
        check(running, candidate)


@pytest.mark.parametrize("drift", (None, "wrong-volume", "wrong-command", "unhealthy", "wrong-network"))
def test_retained_redis_matches_docker_mount_command_network_and_acl(drift, monkeypatch):
    observe = UPGRADE_RUNTIME["redis_observation"]
    row = {
        "Id": "a" * 64, "Image": "sha256:" + "b" * 64, "RestartCount": 0,
        "Config": {"Entrypoint": ["docker-entrypoint.sh"], "WorkingDir": "/data",
                   "Cmd": ["/bin/sh", "-ec", "umask 077\nexec redis-server --aclfile /run/redis-users.acl\n"]},
        "State": {"Running": True, "Status": "running", "Paused": False, "Restarting": False,
                  "Health": {"Status": "healthy"}, "StartedAt": "original-start"},
        "Mounts": [{"Destination": "/data", "Type": "volume", "Driver": "local", "RW": True,
                    "Name": "old_data", "Source": "/docker/volumes/old_data/_data"}],
        "NetworkSettings": {"Networks": {"internal": {"NetworkID": "c" * 64, "DNSNames": ["redis"], "Aliases": None}}},
    }
    if drift == "wrong-volume":
        row["Mounts"][0]["Source"] = "/wrong"
    if drift == "wrong-command":
        row["Config"]["Cmd"][2] = "exec redis-server --aclfile /run/redis-users.acl --save ''"
    if drift == "unhealthy":
        row["State"]["Health"]["Status"] = "unhealthy"
    if drift == "wrong-network":
        row["NetworkSettings"]["Networks"]["internal"]["DNSNames"] = []

    def docker(*args):
        if args == ("volume", "inspect", "old_data"):
            return json.dumps([{"Name": "old_data", "Driver": "local", "Mountpoint": "/docker/volumes/old_data/_data"}])
        assert args == ("exec", row["Id"], "sha256sum", "/run/redis-users.acl")
        return "d" * 64 + "  /run/redis-users.acl"

    monkeypatch.setitem(observe.__globals__, "docker", docker)
    if drift is None:
        redis, retained = observe(row)
        assert redis["acl_sha256"] == "d" * 64
        assert retained["network_id"] == "c" * 64
        assert retained["started_at"] == "original-start"
    else:
        with pytest.raises(ValueError):
            observe(row)


def test_upgrade_samples_live_services_before_and_after_writer_shutdown(evidence, monkeypatch):
    current, prior, redis_records, runtime, receipt_hashes = evidence
    observe = UPGRADE_RUNTIME["observe"]
    scope = observe.__globals__
    record = {"reviewed_prior_fleet": "/prior.json", "reviewed_prior_fleet_sha256": "a" * 64,
              "reviewed_runtime": "/runtime.json", "reviewed_runtime_sha256": "b" * 64,
              "tablet_installation_id": TABLET}
    retained = {"redis": current["redis"], "started_at": "unchanged-docker-start"}
    statuses = dict.fromkeys(READINESS["SERVICES"], "running")
    events = []
    samples = []

    def service(project, service):
        assert project == "erp-qa"
        events.append(service)
        state = statuses[service]
        return {"Id": service, "Image": runtime["image_ids"][service], "State": {
            "Status": state, "Running": state == "running", "Restarting": False, "Paused": False,
        }}

    def query(container, sql):
        assert container == "postgres"
        if "pg_settings" in sql:
            return json.loads((SCRIPTS.parent / "security/vex/postgres16-pgcrypto-openssl-reviewed.json").read_text())["database_state"]
        kind = "fleet" if "client_installation_guard_function_sha256" in sql else "business_quiescence"
        samples.append(kind)
        return current[kind]

    class Clock:
        @staticmethod
        def now(zone):
            return NOW

    monkeypatch.setitem(scope, "datetime", Clock)
    monkeypatch.setitem(scope, "checked_document", lambda path, sha: {"/prior.json": prior, "/runtime.json": runtime}[path])
    monkeypatch.setitem(scope, "receipts", lambda: (redis_records, receipt_hashes))
    monkeypatch.setitem(scope, "service", service)
    monkeypatch.setitem(scope, "postgres_mount", lambda row: {"Name": "example_pgdata"})
    monkeypatch.setitem(scope, "database_identity", lambda container: {"system_identifier": "example"})
    monkeypatch.setitem(scope, "caddy_storage", lambda row, *args, **kwargs: {"/data": "example_tls"})
    monkeypatch.setitem(scope, "sealed_storage", lambda args: running["storage"])
    monkeypatch.setitem(scope, "redis_observation", lambda row: (current["redis"], retained.copy()))
    monkeypatch.setitem(scope, "query", query)
    def selected_tablet(container, installation, *, build86_start_work):
        assert (container, installation) == ("postgres", TABLET)
        assert not build86_start_work
        samples.append("tablet")
        return copy.deepcopy(current["current_tablet"])

    monkeypatch.setitem(scope, "tablet", selected_tablet)
    monkeypatch.setitem(scope, "read_root_document", lambda path: (saved, "c" * 64))
    args = SimpleNamespace(project="erp-qa", phase="running", baseline=None, baseline_sha256="c" * 64,
                           source_revision=READINESS["BUILD71"], source_archive_sha256=REVIEWED_SOURCE,
                           postgres="postgres", revision=CANDIDATE, apk_root=Path("/example/releases/android"),
                           caddy_config=Path("/example/Caddyfile"))
    running = observe(args, record)
    saved = running["retained"]
    assert set(events) == READINESS["SERVICES"]
    assert running["current"]["fleet"] == current["fleet"]
    assert samples == ["tablet", "business_quiescence", "fleet", "tablet"]
    samples.clear()

    args.phase, args.baseline = "stopped", Path("/sealed.json")
    with pytest.raises(ValueError, match="writer is still running"):
        observe(args, record)
    statuses.update(caddy="exited", backend="exited", frontend="exited")
    assert observe(args, record)["retained"] == saved
    assert samples == ["tablet", "business_quiescence", "fleet", "tablet"]

    args.phase = "redis-only"
    events.clear()
    assert observe(args, record) == {"retained_redis": True}
    assert events == ["redis"]
    retained["started_at"] = "restarted-outside-installer"
    with pytest.raises(ValueError, match="sealed start identity changed"):
        observe(args, record)


@pytest.mark.parametrize("image_matches", (True, False))
def test_caddy_is_created_without_dependencies_and_started_only_after_image_check(image_matches):
    installer = (SCRIPTS / "install-on-vm.sh").read_text()
    routine = "build72_start_caddy() {" + installer.split("build72_start_caddy() {", 1)[1].split("\n}\n")[0] + "\n}\n"
    result = subprocess.run(["bash", "-c", routine + r'''
set -eu
verify_build72_retained_redis() { echo 'redis proof'; }
compose() {
  if [ "$1" = ps ]; then printf '%064d\n' 1; else echo "$*"; fi
}
docker() {
  case "$1" in
    start) echo 'started inspected caddy' >&2 ;;
    *) exit 99 ;;
  esac
}
build72_runtime() { [ "$1" = caddy-before-start ] && [ "$5" = expected ] && [ "$observed" = expected ]; }
observed=$1
build72_start_caddy expected /example/Caddyfile compose
''', "build72-caddy", "expected" if image_matches else "foreign"],
        capture_output=True, text=True, check=False, timeout=5)
    assert result.returncode == (0 if image_matches else 1)
    assert "up --no-start --no-deps --no-build --pull never --force-recreate caddy" in result.stdout
    assert ("started inspected caddy" in result.stderr) == image_matches
    assert result.stdout.count("redis proof") == (2 if image_matches else 1)


def test_postgres_storage_gate_refuses_wrong_mount_or_cluster_before_sql_restore(monkeypatch):
    verify_storage = UPGRADE_RUNTIME["verify_storage"]
    expected_mount = {"Name": "erp_pgdata", "Source": "/volumes/erp_pgdata", "Destination": "/var/lib/postgresql/data"}
    identity = {"system_identifier": "old-cluster", "database_oid": 9, "database_name": "erp"}
    container = {"Id": "test-db", "Image": "expected", "State": {"Status": "created"}}
    actual = {"mount": expected_mount, "identity": identity}
    scope = verify_storage.__globals__
    monkeypatch.setitem(scope, "sealed_storage", lambda args: {"postgres_mount": expected_mount, "database_identity": identity})
    monkeypatch.setitem(scope, "service", lambda project, name: container)
    monkeypatch.setitem(scope, "postgres_mount", lambda row: actual["mount"])
    monkeypatch.setitem(scope, "database_identity", lambda container: actual["identity"])
    args = SimpleNamespace(phase="postgres-before-start", project="erp", container_id="test-db", image_id="expected")
    verify_storage(args)
    actual["mount"] = {**expected_mount, "Name": "other_volume"}
    with pytest.raises(ValueError, match="mount differs"):
        verify_storage(args)
    actual["mount"] = expected_mount
    args.phase = "postgres-before-restore"
    container["State"] = {"Status": "running", "Running": True, "Paused": False, "Restarting": False}
    verify_storage(args)
    actual["identity"] = {**identity, "system_identifier": "wrong-cluster"}
    with pytest.raises(ValueError, match="different PostgreSQL data cluster"):
        verify_storage(args)


def test_successful_deployment_receipt_is_private_bound_and_contains_no_credential(tmp_path, monkeypatch):
    write = UPGRADE_RUNTIME["write_deployment_receipt"]
    read = UPGRADE_RUNTIME["staging_identity"]
    scope = write.__globals__
    repository = (tmp_path / "erp").resolve()
    repository.mkdir()
    receipt_directory = tmp_path / "deployments"
    receipt_directory.mkdir(mode=0o700)
    baseline = Path("/protected/retained-redis.json")
    retained = {"redis": {"image_id": "older-verified-image"}}
    checksums = {"active": "8" * 64, "result": "9" * 64, "hold": "a" * 64}
    images = {name: "sha256:" + "c" * 64 for name in UPGRADE_RUNTIME["CANDIDATE_SERVICES"]}
    running = {"version_name": "3.1.79", "source_git_sha": CANDIDATE,
               "services": {name: {"image_id": image} for name, image in images.items()}}
    args = SimpleNamespace(baseline=baseline, baseline_sha256="d" * 64, revision=CANDIDATE,
                           candidate_source_archive_sha256="e" * 64, project="erp", repo_root=repository)
    observed = []

    def read_protected(path):
        if path == baseline:
            return retained, "d" * 64
        data = path.read_bytes()
        return json.loads(data), hashlib.sha256(data).hexdigest()

    def retained_redis(project, expected, expected_checksums):
        assert (project, expected, expected_checksums) == ("erp", retained, checksums)
        observed.append(project)
        return {"version_name": "3.1.64", "retained": True}

    def verify_schema(project, image):
        assert (project, image) == ("erp", images["postgres"])

    monkeypatch.setitem(scope, "INSTALL_RECEIPTS", receipt_directory)
    monkeypatch.setitem(scope, "read_root_document", read_protected)
    monkeypatch.setitem(scope, "verify_retained_redis", retained_redis)
    monkeypatch.setitem(scope, "verify_live_schema", verify_schema)
    monkeypatch.setitem(scope, "run_path", lambda file: {"ensure_private_state_directories": lambda **kwargs: None})
    monkeypatch.setattr(scope["sys"], "stdin", io.StringIO(json.dumps(running)))
    write(args, {"redis_receipt_sha256": checksums, "owner_credential_file": "/protected/do-not-persist"})

    receipt, = receipt_directory.iterdir()
    assert receipt.name == f"{CANDIDATE}.json"
    assert (receipt.stat().st_mode & 0o777) == 0o600
    assert "credential" not in receipt.read_text()
    project, expected, redis, digest = read(repository, CANDIDATE)
    assert (project, expected, redis) == ("erp", images, {"version_name": "3.1.64", "retained": True})
    assert hashlib.sha256(receipt.read_bytes()).hexdigest() == digest
    assert observed == ["erp", "erp"]
    with pytest.raises(ValueError, match="Build 90 deployment does not match"):
        read(repository, CANDIDATE, build=90)
    with pytest.raises(FileNotFoundError):
        read(repository, "1" * 40)


def test_cli_never_reports_admission(evidence, monkeypatch, capsys):
    main = READINESS["main"]
    current, prior, records, runtime, receipt_sha256 = evidence
    active, result, hold = records
    checked_digest = "7" * 64
    runtime_digest = "a" * 64
    reports = {
        "/current.json": (current, "b" * 64),
        "/prior.json": (prior, checked_digest),
        "/runtime.json": (runtime, runtime_digest),
        str(READINESS["REDIS_REPAIRS"] / "ACTIVE_REDIS_REPAIR.json"): (active, receipt_sha256["active"]),
        active["active_repair_receipt"]: (result, receipt_sha256["result"]),
        active["hold"]: (hold, receipt_sha256["hold"]),
    }
    monkeypatch.setitem(main.__globals__, "read_root_document", lambda path: reports[str(path)])

    class Clock:
        @staticmethod
        def now(zone):
            return NOW

        fromisoformat = datetime.fromisoformat

    monkeypatch.setitem(main.__globals__, "datetime", Clock)
    args = [
        "verify-build72-readiness.py", "--current", "/current.json", "--reviewed-prior-fleet", "/prior.json",
        "--reviewed-prior-fleet-sha256", checked_digest,
        "--reviewed-runtime", "/runtime.json", "--reviewed-runtime-sha256", runtime_digest,
        "--candidate-revision", CANDIDATE, "--tablet-installation-id", TABLET,
    ]
    monkeypatch.setattr("sys.argv", args)
    assert main() == 0
    assert json.loads(capsys.readouterr().out) == {
        "accepted_legacy_queues_retained": 2, "selected_tablet_reported_empty": True,
        "redis_recreation_forbidden": True, "production_admission": False,
    }
    args[args.index(checked_digest)] = "0" * 64
    assert main() == 1
    assert "prior fleet evidence" in capsys.readouterr().err
    args[args.index("0" * 64)] = checked_digest
    args[args.index(runtime_digest)] = "0" * 64
    assert main() == 1
    assert "runtime baseline" in capsys.readouterr().err


def test_upgrade_checks_live_postgres_crypto_catalogue_read_only_and_fails_closed(monkeypatch):
    probe = UPGRADE_RUNTIME["verify_postgres_crypto_runtime"]
    expected = json.loads((SCRIPTS.parent / "security/vex/postgres16-pgcrypto-openssl-reviewed.json").read_text())["database_state"]
    observed = copy.deepcopy(expected)
    statements = []

    def query(container, statement):
        assert container == "postgres"
        statements.append(statement)
        return observed

    monkeypatch.setitem(probe.__globals__, "query", query)
    probe("postgres")
    assert statements and "BEGIN READ ONLY;" in statements[0]
    assert all(name in statements[0] for name in ("pg_settings", "pg_extension", "pg_proc", "pg_db_role_setting"))
    observed["settings"]["shared_preload_libraries"] = "unreviewed"
    with pytest.raises(ValueError, match="crypto/preload/extension"):
        probe("postgres")

    def unavailable(*args):
        raise OSError("database unavailable")

    monkeypatch.setitem(probe.__globals__, "query", unavailable)
    with pytest.raises(OSError):
        probe("postgres")


@pytest.fixture()
def normally_closed_tablet(evidence):
    tablet = evidence[0]["current_tablet"]
    company = "33333333-3333-4333-8333-333333333333"
    terminal = "44444444-4444-4444-8444-444444444444"
    shift_id = "55555555-5555-4555-8555-555555555555"
    closer = "66666666-6666-4666-8666-666666666666"
    action = "77777777-7777-4777-8777-777777777777"
    tablet.update({
        "company_id": company, "terminal_id": terminal,
        "observed_at": "2026-11-17T10:28:59Z",
        "last_successful_sync_at": "2026-11-16T22:08:18Z",
        "last_seen_at": "2026-11-16T22:08:19Z",
        "close_fence": {
            "schema_version": 1, "latest_shift_count": 1, "later_shift_count": 0,
            "normal_close_count": 1, "recovery_close_count": 0,
            "shift": {
                "id": shift_id, "company_id": company, "terminal_id": terminal,
                "status": "closed", "closed_by": closer,
                "opened_at": "2026-11-16T08:29:02Z",
                "created_at": "2026-11-16T08:29:02.100000Z",
                "opening_received_at": "2026-11-16T08:29:02.200000Z",
                "closed_at": "2026-11-16T22:11:08.179946Z",
                "opening_protocol_revision": 1, "opening_client_platform": "android",
                "opening_client_installation_id": TABLET, "opening_action_id": "shift-open:" + action,
            },
            "normal_close": {
                "id": 123, "action": "shift_closed", "entity_type": "Shift", "entity_id": shift_id,
                "company_id": company, "terminal_id": terminal, "actor_user_id": closer,
                "client_platform": "android", "client_version_code": 71,
                "client_action_id": "shift-close:" + action, "action_code": "SHF-CLS",
                "stage": "committed", "outcome": "completed",
                "created_at": "2026-11-16T22:11:08.137664Z",
                "before_status": "open", "after_status": "closed", "after_closed_by": closer,
            },
        },
    })
    return tablet


def test_normal_close_admits_exact_shift_without_requiring_audit_after_close(evidence, normally_closed_tablet):
    verify(evidence)
    assert normally_closed_tablet["close_fence"]["normal_close"]["created_at"] < normally_closed_tablet["close_fence"]["shift"]["closed_at"]
    assert evidence[0]["fleet"]["pending_outbox_count"] == 5


@pytest.mark.parametrize(("build", "tablet_build", "tablet_version"), [
    (90, 86, "3.1.79"), (91, 86, "3.1.79"), (91, 90, "3.1.84"),
])
def test_same_schema_upgrade_verifies_reported_predecessor_close_and_historical_fleet(
    evidence, normally_closed_tablet, monkeypatch, build, tablet_build, tablet_version,
):
    current = evidence[0]
    current["fleet"]["database_revision"] = "0105"
    normally_closed_tablet.update(version_code=tablet_build, version_name=tablet_version)
    close = normally_closed_tablet["close_fence"]["normal_close"]
    close["client_version_code"] = tablet_build
    reviewed = {
        "candidate_images": {key: value for key, value in current["image_ids"].items() if key != "redis"},
        "retained_redis": {"redis": {"image_id": current["image_ids"]["redis"]}},
    }
    record = {"tablet_installation_id": TABLET, "reviewed_prior_fleet": "/test/fleet",
              "reviewed_prior_fleet_sha256": "a" * 64}
    known_fleet = copy.deepcopy(current["fleet"])
    verify_capture = UPGRADE_RUNTIME["verify_successor_capture"]
    monkeypatch.setitem(verify_capture.__globals__, "checked_document", lambda *args: known_fleet)
    verify_capture(current, record, reviewed, build=build)
    close["client_version_code"] = 71
    with pytest.raises(ValueError, match=f"completed Build {tablet_build} Android evidence"):
        verify_capture(current, record, reviewed, build=build)
    close["client_version_code"] = tablet_build
    current["fleet"]["client_installation_guard_function_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="historical queues or their write guard changed"):
        verify_capture(current, record, reviewed, build=build)


def test_normal_close_has_no_age_cap_but_capture_is_fresh(evidence, normally_closed_tablet):
    for field in ("last_successful_sync_at", "last_seen_at"):
        normally_closed_tablet[field] = normally_closed_tablet[field].replace("2026-11-16", "2020-01-01")
    for section in ("shift", "normal_close"):
        for field, value in normally_closed_tablet["close_fence"][section].items():
            if field.endswith("_at"):
                normally_closed_tablet["close_fence"][section][field] = value.replace("2026-11-16", "2020-01-01")
    verify(evidence)


@pytest.fixture()
def adopted_build86_tablet(normally_closed_tablet):
    tablet = normally_closed_tablet
    tablet.update(version_code=86, version_name="3.1.79")
    fence = tablet["close_fence"]
    shift = fence["shift"]
    fence["normal_close"].update(client_version_code=86,
                                 client_action_id="shift-close:88888888-8888-4888-8888-888888888888")
    branch = "99999999-9999-4999-8999-999999999999"
    opener = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    fence["start_work_origin"] = {
        "branch_id": branch, "opened_by": opener,
        "receipts": [{
            "id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "shift_id": shift["id"],
            "company_id": shift["company_id"], "branch_id": branch, "terminal_id": shift["terminal_id"],
            "actor_user_id": opener, "installation_id": TABLET, "action_key": shift["opening_action_id"],
            "request_path": "/api/v1/pos/shifts/start-work",
        }],
    }
    return tablet


def test_adopted_close_accepts_same_installation_start_work_and_preserves_the_actor(adopted_build86_tablet):
    READINESS["verify_tablet"](adopted_build86_tablet, TABLET, NOW, build=86)
    fence = adopted_build86_tablet["close_fence"]
    assert fence["start_work_origin"]["opened_by"] != fence["normal_close"]["actor_user_id"]


@pytest.mark.parametrize("field", [
    "id", "shift_id", "company_id", "branch_id", "terminal_id", "actor_user_id", "installation_id",
    "action_key", "request_path",
])
def test_adopted_close_requires_exact_start_work_origin(adopted_build86_tablet, field):
    receipt = adopted_build86_tablet["close_fence"]["start_work_origin"]["receipts"][0]
    receipt[field] = "bad-id" if field == "id" else "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
    with pytest.raises(ValueError, match="Start Work receipt"):
        READINESS["verify_tablet"](adopted_build86_tablet, TABLET, NOW, build=86)


@pytest.mark.parametrize("count", [0, 2])
def test_adopted_close_requires_one_receipt(adopted_build86_tablet, count):
    adopted_build86_tablet["close_fence"]["start_work_origin"]["receipts"] *= count
    with pytest.raises(ValueError, match="one Start Work receipt"):
        READINESS["verify_tablet"](adopted_build86_tablet, TABLET, NOW, build=86)


@pytest.mark.parametrize("key", [TABLET, None, "shift-open:" + TABLET, "shift-close:bad",
                                 "shift-close:11111111-1111-1111-8111-111111111111"])
def test_adopted_close_rejects_malformed_action(adopted_build86_tablet, key):
    adopted_build86_tablet["close_fence"]["normal_close"]["client_action_id"] = key
    with pytest.raises(ValueError, match="canonical close action"):
        READINESS["verify_tablet"](adopted_build86_tablet, TABLET, NOW, build=86)


def test_adopted_close_cannot_use_unextended_proof_or_legacy_client(adopted_build86_tablet):
    tablet = adopted_build86_tablet
    origin = tablet["close_fence"].pop("start_work_origin")
    with pytest.raises(ValueError, match="does not match the retained opening action"):
        READINESS["verify_tablet"](tablet, TABLET, NOW, build=86)
    tablet.update(version_code=71, version_name="3.1.64")
    tablet["close_fence"]["normal_close"]["client_version_code"] = 71
    tablet["close_fence"]["start_work_origin"] = origin
    with pytest.raises(ValueError, match="tablet close fence fields changed"):
        READINESS["verify_tablet"](tablet, TABLET, NOW, build=71)


@pytest.mark.parametrize(("location", "value"), [
    (("pending_outbox_count",), 1),
    (("close_fence", "later_shift_count"), 1),
    (("close_fence", "normal_close_count"), 2),
    (("close_fence", "recovery_close_count"), 1),
    (("close_fence", "normal_close", "outcome"), "failed"),
    (("close_fence", "normal_close", "actor_user_id"), TABLET),
    (("close_fence", "shift", "opening_client_installation_id"), "cccccccc-cccc-4ccc-8ccc-cccccccccccc"),
    (("close_fence", "shift", "opening_protocol_revision"), 0),
])
def test_adopted_close_keeps_existing_close_guards(adopted_build86_tablet, location, value):
    where = adopted_build86_tablet
    for field in location[:-1]:
        where = where[field]
    where[location[-1]] = value
    with pytest.raises(ValueError):
        READINESS["verify_tablet"](adopted_build86_tablet, TABLET, NOW, build=86)


def test_changed_start_work_receipt_rejects_capture_pair(adopted_build86_tablet):
    before = copy.deepcopy(adopted_build86_tablet)
    adopted_build86_tablet["close_fence"]["start_work_origin"]["receipts"].clear()
    with pytest.raises(ValueError, match="changed during capture"):
        READINESS["verify_tablet_capture_pair"](before, adopted_build86_tablet)


def test_normal_close_accepts_later_successful_zero_report(evidence, normally_closed_tablet):
    normally_closed_tablet["last_successful_sync_at"] = "2026-11-16T23:00:00Z"
    normally_closed_tablet["last_seen_at"] = "2026-11-16T23:00:01Z"
    verify(evidence)


@pytest.mark.parametrize(("location", "value"), [
    (("pending_outbox_count",), None), (("pending_outbox_count",), 1),
    (("pending_outbox_count",), False), (("pending_outbox_count",), -1),
    (("version_code",), 72), (("platform",), "ios"),
    (("company_id",), "unknown"), (("terminal_id",), None),
    (("observed_at",), "2026-11-17T10:23:59Z"), (("observed_at",), "2026-11-17T10:29:01Z"),
    (("last_successful_sync_at",), None), (("last_successful_sync_at",), "2026-11-16T08:00:00Z"),
    (("last_seen_at",), "2026-11-16T22:00:00Z"), (("close_fence",), None),
    (("close_fence", "latest_shift_count"), 2), (("close_fence", "later_shift_count"), 1),
    (("close_fence", "normal_close_count"), 0), (("close_fence", "normal_close_count"), 2),
    (("close_fence", "recovery_close_count"), 1), (("close_fence", "schema_version"), True),
    (("close_fence", "shift"), None), (("close_fence", "normal_close"), None),
    (("close_fence", "shift", "status"), "open"),
    (("close_fence", "shift", "closed_by"), None),
    (("close_fence", "shift", "opening_protocol_revision"), True),
    (("close_fence", "shift", "opening_client_platform"), "web"),
    (("close_fence", "shift", "opening_client_installation_id"), "22222222-2222-4222-8222-222222222222"),
    (("close_fence", "shift", "opening_action_id"), "shift-open:77777777-7777-1777-8777-777777777777"),
    (("close_fence", "shift", "closed_at"), None),
    (("close_fence", "shift", "opening_received_at"), "2026-11-16T08:29:01Z"),
    (("close_fence", "normal_close", "id"), True),
    (("close_fence", "normal_close", "entity_type"), "Receipt"),
    (("close_fence", "normal_close", "entity_id"), TABLET),
    (("close_fence", "normal_close", "company_id"), TABLET),
    (("close_fence", "normal_close", "terminal_id"), TABLET),
    (("close_fence", "normal_close", "actor_user_id"), TABLET),
    (("close_fence", "normal_close", "after_closed_by"), TABLET),
    (("close_fence", "normal_close", "client_platform"), "web"),
    (("close_fence", "normal_close", "client_version_code"), 72),
    (("close_fence", "normal_close", "client_action_id"), "shift-close:" + TABLET),
    (("close_fence", "normal_close", "action_code"), "SHF-REC"),
    (("close_fence", "normal_close", "stage"), "requested"),
    (("close_fence", "normal_close", "outcome"), "failed"),
    (("close_fence", "normal_close", "before_status"), "closed"),
    (("close_fence", "normal_close", "after_status"), "open"),
    (("close_fence", "normal_close", "created_at"), "2026-11-16T08:00:00Z"),
])
def test_normal_close_refuses_unproven_or_changed_evidence(evidence, normally_closed_tablet, location, value):
    target = normally_closed_tablet
    for key in location[:-1]:
        target = target[key]
    target[location[-1]] = value
    with pytest.raises(ValueError):
        verify(evidence)


def test_fresh_zero_report_keeps_original_path(evidence, normally_closed_tablet):
    normally_closed_tablet["last_successful_sync_at"] = "2026-11-17T10:28:00Z"
    normally_closed_tablet["last_seen_at"] = "2026-11-17T10:28:30Z"
    normally_closed_tablet["close_fence"] = None
    verify(evidence)


@pytest.mark.parametrize("mutation", ["queue", "close", "reversed", "missing"])
def test_capture_pair_refuses_concurrent_selected_tablet_change(normally_closed_tablet, mutation):
    before, after = copy.deepcopy(normally_closed_tablet), copy.deepcopy(normally_closed_tablet)
    if mutation == "queue":
        after["pending_outbox_count"] = 1
    elif mutation == "close":
        after["close_fence"]["recovery_close_count"] = 1
    elif mutation == "missing":
        after.pop("observed_at")
    else:
        after["observed_at"] = "2026-11-17T10:28:58Z"
    with pytest.raises(ValueError):
        READINESS["verify_tablet_capture_pair"](before, after)


def test_capture_pair_allows_only_forward_server_capture_time(normally_closed_tablet):
    after = copy.deepcopy(normally_closed_tablet)
    after["observed_at"] = "2026-11-17T10:29:00Z"
    READINESS["verify_tablet_capture_pair"](normally_closed_tablet, after)


@pytest.mark.parametrize("build86_start_work", [False, True])
def test_tablet_capture_uses_one_readonly_snapshot_and_selected_parameter(monkeypatch, build86_start_work):
    scope = UPGRADE_RUNTIME["tablet"].__globals__
    calls = []
    monkeypatch.setitem(scope, "query", lambda *args: calls.append(args) or {"captured": True})
    assert scope["tablet"]("postgres-id", TABLET, build86_start_work=build86_start_work) == {"captured": True}
    container, sql, option, selected, *flags = calls.pop()
    assert container == "postgres-id" and option == "-v" and selected == "selected=" + TABLET
    assert flags == (["-v", "build86_start_work=1"] if build86_start_work else [])
    assert "BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;" in sql
    assert "installation_id = :'selected'::uuid" in sql
    assert "ORDER BY created_at DESC, id DESC" in sql
    assert "'latest_shift_count'" in sql and "'later_shift_count'" in sql
    assert "shift_android_origin_recovery_close" in sql and "shift_closed" in sql
    assert "'pending_outbox_count', c.pending_outbox_count" in sql
    assert "'observed_at', to_char(clock_timestamp()" in sql
    assert not any(word in sql.upper().split() for word in ("INSERT", "UPDATE", "DELETE", "TRUNCATE"))


def test_build91_accepts_only_the_corrected_build90_deployment_receipt(monkeypatch):
    verify = UPGRADE_RUNTIME["successor_predecessor"]
    predecessor = "f450007ee42c2a109ff648b8e95ddf4e8b63b6cc"
    args = SimpleNamespace(build=91, repo_root=Path("/srv/erp"), project="erp",
                           source_revision=predecessor, source_archive_sha256="a" * 64)
    receipt = {"project": "erp", "source_archive_sha256": "a" * 64}
    def read(root, revision, build):
        assert (root, revision, build) == (args.repo_root, predecessor, 90)
        return receipt, "b" * 64
    monkeypatch.setitem(verify.__globals__, "read_deployment_receipt", read)
    record = {"predecessor_receipt_sha256": "b" * 64}
    assert verify(args, record) == receipt
    args.source_revision = UPGRADE_RUNTIME["BUILD86_REVISION"]
    with pytest.raises(ValueError, match="accepted Build 90 receipt"):
        verify(args, record)


@pytest.fixture
def retained_capture(evidence, normally_closed_tablet):
    current = evidence[0]
    tablet = normally_closed_tablet
    tablet.update(version_code=90, version_name="3.1.84", pending_outbox_count=2)
    tablet["close_fence"]["normal_close"]["client_version_code"] = 90
    current["fleet"]["database_revision"] = "0105"
    prior = copy.deepcopy(current["fleet"])
    row = {key: tablet[key] for key in READINESS["TABLET_REPORT_FIELDS"] | {"company_id", "terminal_id"}}
    row["row_id"] = "66666666-4444-4444-8444-444444444444"
    projection = ("row_id", "installation_id", "company_id", "terminal_id", "platform", "version_name",
                  "version_code", "pending_outbox_count", "last_successful_sync_at", "last_seen_at")
    row["identity_sha256"] = hashlib.sha256("\x1f".join(str(row[key]) for key in projection).encode()).hexdigest()
    fleet = current["fleet"]
    fleet["nonzero_installations"].append(row)
    fleet["nonzero_installations_identity_sha256"] = hashlib.sha256(
        "\n".join(item["identity_sha256"] for item in fleet["nonzero_installations"]).encode()
    ).hexdigest()
    fleet["pending_outbox_count"] += 2
    fleet["nonzero_installation_count"] += 1
    proof = {"selected_row": copy.deepcopy(row), "reviewed_fleet": "/test/reviewed", "reviewed_fleet_sha256": "d" * 64,
             "shift_id": tablet["close_fence"]["shift"]["id"], "close_audit_id": tablet["close_fence"]["normal_close"]["id"]}
    return current, prior, proof


@pytest.mark.parametrize("drift", ["", "wrong-selected", "row", "telescoped", "legacy", "guard", "all-installations",
                                   "close-audit", "new-shift", "fresh-partial", "busy", "zero-lane", "different-build"])
def test_successor_release_gate_consumes_original_nonzero_telemetry(retained_capture, monkeypatch, drift):
    current, prior, proof = retained_capture
    live_proof = copy.deepcopy(current["fleet"])
    verify = UPGRADE_RUNTIME["verify_successor_capture"]
    monkeypatch.setitem(verify.__globals__, "reviewed_retention", lambda _: (proof, {}))
    monkeypatch.setitem(verify.__globals__, "checked_document",
                        lambda path, sha: prior if path == "/test/prior" else live_proof)
    record = {"schema_version": 2, "tablet_installation_id": TABLET, "reviewed_prior_fleet": "/test/prior",
              "reviewed_prior_fleet_sha256": "a" * 64}
    reviewed = {"candidate_images": {k: v for k, v in current["image_ids"].items() if k != "redis"},
                "retained_redis": {"redis": {"image_id": current["image_ids"]["redis"]}}}
    bus, fleet, tablet = current["business_quiescence"], current["fleet"], current["current_tablet"]
    if drift == "wrong-selected":
        record["tablet_installation_id"] = "99999999-1111-4111-8111-111111111111"
    elif drift == "row":
        proof["selected_row"]["identity_sha256"] = "b" * 64
    elif drift == "telescoped":
        # Aggregate pending can stay constant even if individual queues move.
        fleet["nonzero_installations"][-1]["pending_outbox_count"] = 1
        fleet["nonzero_installations"][0]["pending_outbox_count"] += 1
    elif drift == "legacy":
        prior["nonzero_installations"] = []
    elif drift == "guard":
        fleet["client_installation_guard_function_sha256"] = "f" * 64
    elif drift == "all-installations":
        fleet["all_installations_identity_sha256"] = "a" * 64
    elif drift == "close-audit":
        proof["close_audit_id"] += 1
    elif drift == "new-shift":
        tablet["close_fence"]["later_shift_count"] = 1
    elif drift == "fresh-partial":
        tablet["pending_outbox_count"] = 0
    elif drift == "busy":
        bus["active_or_paused_gaming_sessions"] = 1
    elif drift == "zero-lane":
        record["schema_version"] = 1
    if drift:
        with pytest.raises(ValueError):
            verify(current, record, reviewed, build=90 if drift == "different-build" else 91)
    else:
        original = copy.deepcopy((current, prior, proof))
        verify(current, record, reviewed, build=91)
        assert (current, prior, proof) == original
        assert tablet["pending_outbox_count"] == 2


@pytest.mark.parametrize("change", ["", "stale", "tenant", "superseded", "other-pending", "missing-row"])
def test_retained_lane_accepts_only_genuine_later_selected_zero(retained_capture, change):
    current, prior, proof = retained_capture
    original = copy.deepcopy(current["fleet"])
    current["fleet"] = copy.deepcopy(prior)
    tablet = current["current_tablet"]
    tablet.update(pending_outbox_count=0, last_successful_sync_at="2026-11-17T10:27:00Z",
                  last_seen_at="2026-11-17T10:28:00Z")
    if change == "stale":
        tablet["last_successful_sync_at"] = proof["selected_row"]["last_successful_sync_at"]
    elif change == "tenant":
        tablet["company_id"] = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
    elif change == "superseded":
        tablet["close_fence"]["later_shift_count"] = 1
    elif change == "other-pending":
        current["fleet"]["pending_outbox_count"] += 1
    elif change == "missing-row":
        current["fleet"]["all_installations_identity_sha256"] = "e" * 64
    verify = UPGRADE_RUNTIME["RETAINED"]["verify_live"]
    if change:
        with pytest.raises(ValueError):
            verify(current, prior, original, proof, TABLET)
    else:
        verify(current, prior, original, proof, TABLET)
        assert proof["selected_row"]["pending_outbox_count"] == 2
        assert current["current_tablet"]["pending_outbox_count"] == 0


@pytest.mark.parametrize("drained", [False, True])
def test_quiesced_transition_keeps_pinned_fleet_through_copy_restore_and_post(retained_capture, monkeypatch, drained):
    current, prior, proof = retained_capture
    transition = run_path(str(SCRIPTS / "verify-build72-transition.py"))
    # PostgreSQL inventory validation is independently exercised by migration tests.
    monkeypatch.setitem(transition["PREVIOUS"], "inventory", lambda inventory, head: None)
    before = {"database_identity": {"system_identifier": "123"}}
    approved = (copy.deepcopy(current["fleet"]), proof["selected_row"], prior)
    fleet = copy.deepcopy(prior if drained else current["fleet"])
    transition["verify_same_schema_before"](before, fleet, admission=approved)
    transition["verify_same_schema_fleet"](fleet, copy.deepcopy(fleet), admission=approved)
    transition["verify_same_schema_after"](before, fleet, copy.deepcopy(before), copy.deepcopy(fleet), admission=approved)
    if not drained:
        with pytest.raises(ValueError):
            transition["verify_same_schema_before"](before, fleet)
    changed = {**fleet, "all_installations_identity_sha256": "f" * 64}
    with pytest.raises(ValueError):
        transition["verify_same_schema_after"](before, fleet, before, changed, admission=approved)
