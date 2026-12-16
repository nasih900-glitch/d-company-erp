"""Bind the approved .94 exception to original bytes, actual reports, and successful CI."""

import copy
import hashlib
import json
import re
import subprocess
from pathlib import Path
from runpy import run_path

import pytest


ROOT = Path(__file__).resolve().parents[1]
RETENTION = run_path(str(ROOT / "infra/scripts/verify-build91-retained-work.py"))
REPLAY = run_path(str(ROOT / "scripts/build91_replay_receipt.py"))


def sha(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()


@pytest.fixture
def documents():
    app = RETENTION["APP"]
    signer = RETENTION["SIGNER"]
    predecessor = RETENTION["PREDECESSOR_APK"]
    name = "d-company-erp-v3.1.94-direct.apk"
    identity = {"git_sha": "c" * 40, "workflow_run_id": "123", "workflow_run_attempt": "1"}
    manifest = {**identity, "application_id": app, "variant": "directRelease", "version_code": 91,
                "release_ref": "v3.1.94", "version_name": "3.1.94", "signing_certificate_sha256": signer,
                "api_base_url": "https://dcompany.duckdns.org/api/v1/", "apk_filename": name,
                "apk_download_url": "https://dcompany.duckdns.org/downloads/android/" + name,
                "apk_size_bytes": 4321, "apk_sha256": "a" * 64}
    network = {"airplane_mode": "enabled", "wifi": "0", "mobile_data": "0", "default_network": "none",
               "routes": "", "ipv4_app_egress": "-j REJECT", "ipv6_app_egress": "-j REJECT"}
    samples = {"cached_bill": [{"id": "held"}], "pending_payment": [{"targetOrderId": "held", "syncState": "pending"}],
               "pending_sale": [{"localId": "sale", "syncState": "pending"}], "pending_sale_line": [{"orderLocalId": "sale"}]}
    schema = json.loads((ROOT / "android-native/app/schemas/cloud.dcompany.erp.core.db.ErpDatabase/58.json").read_text())
    names = sorted([e["tableName"] for e in schema["database"]["entities"]] + ["room_master_table", "android_metadata", "sqlite_sequence"])
    state = {name: {"row_count": 1, "sha256": "9" * 64} for name in names}
    snapshot = {"integrity": "ok", "foreign_key_errors": [], "user_version": 58, "room_identity": [{"id": 42, "identity_hash": schema["database"]["identityHash"]}],
                "table_names": names, "table_state": state, "schema_sha256": "e" * 64, "sample_rows": samples}
    common = {"network": network, "snapshot": snapshot, "serial": "emulator-5554", "avd": "offline", "uid": "10281",
              "package": app, "app_crash_or_anr_events": [], "first_install_time": "2026-12-10 12:00:00"}
    before = {**common, "version_code": 90, "version_name": "3.1.84", "installed_apk_sha256": predecessor,
              "last_update_time": "2026-12-10 12:00:00"}
    after = {**common, "version_code": 91, "version_name": "3.1.94", "installed_apk_sha256": manifest["apk_sha256"],
             "last_update_time": "2026-12-16 08:00:00"}
    launch = "Status: ok\nLaunchState: COLD\nActivity: " + app + "/.MainActivity"
    upgrade = {**identity, "application_id": app, "version_name": "3.1.94", "version_code": 91,
               "result": "passed", "signing_certificate_sha256": signer, "predecessor_sha256": predecessor,
               "installed_sha256": manifest["apk_sha256"], "install": "Success", "network": "offline", "network_checks": network,
               "cold_launches": [launch, launch], "launch_crashes": 0, "snapshot": snapshot,
               "serial": common["serial"], "avd": common["avd"], "first_install_time": common["first_install_time"],
               "baseline_update_time": before["last_update_time"], "upgrade_update_time": after["last_update_time"]}
    replay = {**identity, "schema_version": 1, "passed": sorted(REPLAY["CASES"]), "junit_sha256": "f" * 64}
    ready = RETENTION["READY"]
    fleet = {"schema_version": 1, "database_revision": "0105", **dict.fromkeys(ready["FLEET_COUNTS"], 0),
             **dict.fromkeys(ready["FLEET_GUARD_HASHES"], "9" * 64), "all_installations_identity_sha256": "1" * 64,
             "nonzero_installations_identity_sha256": hashlib.sha256(b"").hexdigest(), "nonzero_installations": [],
             "client_installation_guard_trigger_count": 1}
    row = {"row_id": "11111111-1111-4111-8111-111111111110", "installation_id": "11111111-1111-4111-8111-111111111111",
           "company_id": "11111111-1111-4111-8111-111111111112", "terminal_id": "11111111-1111-4111-8111-111111111113",
           "platform": "android", "version_name": "3.1.84", "version_code": 90, "pending_outbox_count": 2,
           "last_successful_sync_at": "2026-12-16T01:00:00Z", "last_seen_at": "2026-12-16T01:00:00Z"}
    row["identity_sha256"] = hashlib.sha256("\x1f".join(str(x) for x in row.values()).encode()).hexdigest()
    fleet.update(installation_row_count=1, nonzero_installation_count=1, pending_outbox_count=2, nonzero_installations=[row],
                nonzero_installations_identity_sha256=hashlib.sha256(row["identity_sha256"].encode()).hexdigest())
    return {k: copy.deepcopy(v) for k, v in dict(ci_manifest=manifest, before_offline=before, after_offline=after,
                                                 offline_upgrade=upgrade, replay_receipt=replay, reviewed_fleet=fleet).items()}


def check(docs):
    record = {"candidate_revision": "c" * 40, "candidate_source_archive_sha256": "b" * 64}
    record["tablet_installation_id"] = "11111111-1111-4111-8111-111111111111"
    proof = {"schema_version": 1, "candidate_revision": record["candidate_revision"],
             "candidate_source_archive_sha256": record["candidate_source_archive_sha256"],
             "selected_row": docs["reviewed_fleet"]["nonzero_installations"][0], "shift_id": "11111111-1111-4111-8111-111111111111",
             "close_audit_id": 17}
    for k in docs:
        proof[k], proof[k + "_sha256"] = "/test/" + k, sha(docs[k])
    def checked(path, digest):
        doc = docs[Path(path).name]
        assert sha(doc) == digest
        return doc
    return RETENTION["verify_artifacts"](proof, record, checked)


@pytest.mark.parametrize(("doc", "field", "bad"), [
    ("ci_manifest", "version_name", "3.1.93"), ("ci_manifest", "release_ref", "v3.1.93"),
    ("ci_manifest", "apk_sha256", "e" * 64), ("ci_manifest", "variant", "release"),
    ("offline_upgrade", "signing_certificate_sha256", "0" * 64), ("offline_upgrade", "predecessor_sha256", "a" * 64),
    ("before_offline", "installed_apk_sha256", "b" * 64), ("after_offline", "first_install_time", "reinstalled"),
    ("offline_upgrade", "cold_launches", []), ("offline_upgrade", "launch_crashes", 1),
    ("after_offline", "uid", "11111"), ("after_offline", "network", {}), ("after_offline", "snapshot", {}),
    ("replay_receipt", "passed", []), ("replay_receipt", "workflow_run_attempt", "3"),
])
def test_rejects_mismatched_signed_upgrade_documents(documents, doc, field, bad):
    documents[doc][field] = bad
    with pytest.raises(ValueError):
        check(documents)


def test_accepts_linked_byte_for_byte_offline_proof(documents):
    assert check(documents) == documents["ci_manifest"]


@pytest.mark.parametrize("corruption", ["omitted", "skipped", "duplicate", "failed", "unrelated-failure", ""])
def test_replay_receipt_compiles_only_from_complete_actual_junit(tmp_path, corruption):
    rows = []
    for i, name in enumerate(sorted(REPLAY["CASES"])):
        classname, method = name.rsplit(".", 1)
        evidence = "<skipped/>" if i == 0 and corruption == "skipped" else ""
        if i == 0 and corruption == "failed":
            evidence = "<failure/>"
        row = f'<testcase classname="tests.integration.{classname}" name="{method}">{evidence}</testcase>'
        if i or corruption != "omitted":
            rows.append(row)
        if i == 0 and corruption == "duplicate":
            rows.append(row)
    if corruption == "unrelated-failure":
        rows.append('<testcase classname="other" name="test_other"><error/></testcase>')
    junit = tmp_path / "suite.xml"
    junit.write_text("<testsuites><testsuite>" + "".join(rows) + "</testsuite></testsuites>")
    if corruption:
        with pytest.raises(ValueError):
            REPLAY["produce"](junit, "a" * 40, "38", "1")
    else:
        assert REPLAY["produce"](junit, "a" * 40, "38", "1")["junit_sha256"] == hashlib.sha256(junit.read_bytes()).hexdigest()


def test_activation_queries_match_the_psql_capture_used_to_authorize_the_offer():
    """The backend runs parameterized SELECTs in its Owner activation transaction."""
    sources = ROOT / "infra/scripts"
    resources = ROOT / "backend/app/services/client_updates/build91_sql"
    fleet = (sources / "verify-build45-pending-state.sql").read_text()
    fleet_select = fleet[fleet.index("WITH installation_rows AS"):].split("\\set QUIET", 1)[0]
    assert (resources / "fleet.sql").read_text().strip() == fleet_select.strip()
    tablet = (sources / "verify-build77-tablet-close.sql").read_text()
    select = "WITH selected AS" + tablet.split("WITH selected AS", 1)[1].split("\nCOMMIT;", 1)[0]
    assert (resources / "tablet.sql").read_text().strip() == select.replace(
        ":'selected'::uuid", "CAST(:installation_id AS uuid)"
    ).replace("\\if :{?build86_start_work}\n", "").replace("\\endif\n", "").strip()
    business = (sources / "verify-production-business-quiescence.sql").read_text()
    selects = business.split("BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;", 1)[1].split("\\else", 1)[0]
    selects = re.sub(r"--[^\n]*\n", "", selects).replace(
        "SELECT to_regclass('public.google_sheets_deliveries') IS NOT NULL\n    AS sheets_delivery_table_present\n"
        "\\gset\n\\if :sheets_delivery_table_present\n", ""
    )
    source_queries = [query.strip() for query in selects.split("\\gset business_") if query.strip()]
    actual = (resources / "business.sql").read_text()
    for number, query in enumerate(source_queries):
        assert actual.count(f"(\n{query}\n) b{number}") == 1
    assert actual.count("to_jsonb(b") == len(source_queries)


@pytest.mark.parametrize("changed_digest", [False, True])
def test_actual_installer_transition_cli_binds_its_complete_root_manifest(tmp_path, monkeypatch, documents, changed_digest):
    import sys

    scripts = ROOT / "infra/scripts"
    runtime = run_path(str(scripts / "verify-build72-upgrade-runtime.py"))
    transition = run_path(str(scripts / "verify-build72-transition.py"))
    # Exercise every CLI layer using actual JSON and actual checksums. The
    # root-only filesystem boundary is independently exercised in sudo CI.
    def save(name, doc):
        path = tmp_path / name
        data = json.dumps(doc, sort_keys=True).encode()
        path.write_bytes(data)
        return str(path), hashlib.sha256(data).hexdigest()
    def read(path):
        data = Path(path).read_bytes()
        return json.loads(data), hashlib.sha256(data).hexdigest()
    monkeypatch.setitem(runtime["inputs"].__globals__, "read_root_document", read)
    monkeypatch.setitem(transition["main"].__globals__, "run_path", lambda _: runtime)
    ci = documents["ci_manifest"]
    fleet = documents["reviewed_fleet"]
    row = fleet["nonzero_installations"][0]
    prior = {**fleet, "pending_outbox_count": 0, "nonzero_installation_count": 0, "nonzero_installations": [],
             "nonzero_installations_identity_sha256": hashlib.sha256(b"").hexdigest()}
    prior_path, prior_sha = save("prior", prior)
    proof = {"schema_version": 1, "candidate_revision": ci["git_sha"], "candidate_source_archive_sha256": "b" * 64,
             "selected_row": row, "shift_id": "11111111-1111-4111-8111-111111111118", "close_audit_id": 17}
    for key, doc in documents.items():
        proof[key], proof[key + "_sha256"] = save(key, doc)
    evidence_path, evidence_sha = save("proof", proof)
    record = {"schema_version": 2, "candidate_revision": ci["git_sha"], "candidate_source_archive_sha256": "b" * 64,
              "tablet_installation_id": row["installation_id"], "predecessor_receipt_sha256": "d" * 64,
              "owner_credential_file": str(tmp_path / "owner"), "reviewed_prior_fleet": prior_path,
              "reviewed_prior_fleet_sha256": prior_sha, "retained_work_evidence": evidence_path,
              "retained_work_evidence_sha256": evidence_sha}
    manifest_path, digest = save("manifest", record)
    empty_hash = hashlib.sha256(b"").hexdigest()
    inventory = {"kind": "build55-full-transition-v2", "schema_version": 2, "database_revision": "0105",
                 "tables": {key: {"row_count": 1, "row_sha256": "1" * 64} for key in ("shifts", "alembic_version", "client_installations")},
                 "sequences": {}}
    for prefix in transition["PREVIOUS"]["CATALOGUE_ADDITIONS"]:
        inventory.update({prefix + "_catalog_rows": [], prefix + "_catalog_row_count": 0, prefix + "_catalog_sha256": empty_hash})
    state, _ = save("inventory", inventory)
    fleet_path = proof["reviewed_fleet"]
    prefix = ["transition", "--successor-build", "91", "--build91-manifest", manifest_path,
              "--build91-manifest-sha256", "0" * 64 if changed_digest else digest, "--candidate-revision", ci["git_sha"],
              "--candidate-archive-sha256", "b" * 64]
    for command in (["pre", state, fleet_path], ["fleet-equal", fleet_path, fleet_path], ["post", state, fleet_path, state, fleet_path]):
        monkeypatch.setattr(sys, "argv", prefix + command)
        if changed_digest:
            with pytest.raises(SystemExit) as refused:
                transition["main"]()
            assert refused.value.code == 1
        else:
            transition["main"]()


def test_candidate_opens_the_original_build90_room_database_with_the_same_schema_and_migrations():
    predecessor = "f450007ee42c2a109ff648b8e95ddf4e8b63b6cc"
    base = "android-native/app/"
    for path in ("schemas/cloud.dcompany.erp.core.db.ErpDatabase/58.json",
                 "src/main/java/cloud/dcompany/erp/core/db/Dao.kt",
                 "src/main/java/cloud/dcompany/erp/core/db/Migrations.kt"):
        previous = subprocess.check_output(["git", "show", f"{predecessor}:{base}{path}"], cwd=ROOT)
        assert (ROOT / base / path).read_bytes() == previous
    app = "src/main/java/cloud/dcompany/erp/DCompanyApp.kt"
    previous = subprocess.check_output(["git", "show", f"{predecessor}:{base}{app}"], cwd=ROOT, text=True)
    current = (ROOT / base / app).read_text()
    start = 'Room.databaseBuilder(this, ErpDatabase::class.java, "dcompany.db")'
    assert previous.split(start, 1)[1].split(".build()", 1)[0] == current.split(start, 1)[1].split(".build()", 1)[0]
