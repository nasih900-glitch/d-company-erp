"""Evidence for the optional 3.1.84 → 3.1.94 upgrade retaining two reported items."""

from __future__ import annotations

import hashlib
from pathlib import Path
import re
from runpy import run_path

READY = run_path(str(Path(__file__).with_name("verify-build72-readiness.py")))
require = READY["require"]
PREDECESSOR_APK = "d1f0ceb0c2f55c11adbe5a8bc0a95cc839f984094a0067d82889d083059652e6"
SIGNER = "553081141804d5f71b2b04afb5ba9107e65df86147fa457c19bac948b7e78fe1"
APP = "cloud.dcompany.erp"
VERSION = "3.1.94"
ROOM58_TABLES_SHA256 = "6c2c62df9c4aceef6c1a704ef30eef8c709ffa6b87987aa22a0d853464611cc4"
ROOM58_IDENTITY = "574a6d692c78b1df5871b492ac9df4f3"
DOCUMENTS = ("ci_manifest", "offline_upgrade", "before_offline", "after_offline", "replay_receipt", "reviewed_fleet")


def verify_artifacts(proof: dict, record: dict, checked_document) -> dict:
    fields = {"schema_version", "candidate_revision", "candidate_source_archive_sha256", "selected_row",
              "shift_id", "close_audit_id"}
    READY["check_fields"](proof, fields | set(DOCUMENTS) | {key + "_sha256" for key in DOCUMENTS}, "retention evidence")
    require(type(proof["schema_version"]) is int and proof["schema_version"] == 1
            and all(proof[key] == record[key] for key in ("candidate_revision", "candidate_source_archive_sha256"))
            and READY["canonical_uuid"](proof["shift_id"])
            and type(proof["close_audit_id"]) is int and proof["close_audit_id"] > 0,
            "retention evidence source or shift binding is invalid")
    docs = {}
    for key in DOCUMENTS:
        path = proof[key]
        require(isinstance(path, str) and Path(path).is_absolute() and str(Path(path)) == path
                and ".." not in Path(path).parts and not any(c in path for c in "\0\r\n\t"), "invalid retained evidence path")
        READY["check_hex"](proof[key + "_sha256"], 64, key)
        docs[key] = checked_document(path, proof[key + "_sha256"])
    manifest = docs["ci_manifest"]
    name = "d-company-erp-v" + VERSION + "-direct.apk"
    require(manifest["git_sha"] == record["candidate_revision"] and manifest["application_id"] == APP
            and manifest["variant"] == "directRelease" and type(manifest["version_code"]) is int
            and manifest["version_code"] == 91 and manifest["version_name"] == VERSION
            and manifest["release_ref"] == "v" + VERSION and manifest["signing_certificate_sha256"] == SIGNER
            and manifest["api_base_url"] == "https://dcompany.duckdns.org/api/v1/"
            and manifest["apk_filename"] == name
            and manifest["apk_download_url"] == "https://dcompany.duckdns.org/downloads/android/" + name
            and type(manifest["apk_size_bytes"]) is int and 0 < manifest["apk_size_bytes"] <= 512 * 1024 * 1024,
            "CI manifest is not the exact direct-channel candidate")
    READY["check_hex"](manifest["apk_sha256"], 64, "signed direct APK")
    require(manifest["apk_sha256"] != PREDECESSOR_APK, "candidate APK matches predecessor")
    identity = ("git_sha", "workflow_run_id", "workflow_run_attempt")
    for key in identity[1:]:
        require(isinstance(manifest[key], str) and re.fullmatch(r"[1-9][0-9]*", manifest[key]), "invalid CI identity")
    replay = docs["replay_receipt"]
    verifier = run_path(str(Path(__file__).resolve().parents[2] / "scripts/build91_replay_receipt.py"))
    verifier["verify_receipt"](replay)
    require(all(replay[key] == manifest[key] for key in identity), "replay tests are from a different CI run")
    before, after, upgrade = (docs[key] for key in ("before_offline", "after_offline", "offline_upgrade"))
    require(all(upgrade[key] == manifest[key] for key in identity + ("application_id", "signing_certificate_sha256",
                                                                      "version_code", "version_name"))
            and upgrade["predecessor_sha256"] == PREDECESSOR_APK and upgrade["installed_sha256"] == manifest["apk_sha256"]
            and upgrade["result"] == "passed" and upgrade["network"] == "offline" and upgrade["launch_crashes"] == 0
            and upgrade["install"].splitlines()[-1:] == ["Success"], "signed offline upgrade is unverified")
    launches = upgrade["cold_launches"]
    require(isinstance(launches, list) and len(launches) >= 2 and all(
        isinstance(launch, str) and {"Status: ok", "LaunchState: COLD", "Activity: " + APP + "/.MainActivity"}
        <= set(launch.splitlines()) for launch in launches), "repeated offline cold launch was not verified")
    require(before["package"] == after["package"] == APP and before["version_name"] == "3.1.84"
            and type(before["version_code"]) is int and before["version_code"] == 90
            and after["version_code"] == 91 and after["version_name"] == VERSION
            and before["installed_apk_sha256"] == PREDECESSOR_APK and after["installed_apk_sha256"] == manifest["apk_sha256"]
            and before["app_crash_or_anr_events"] == after["app_crash_or_anr_events"] == []
            and before["first_install_time"] == after["first_install_time"] == upgrade["first_install_time"]
            and before["last_update_time"] == upgrade["baseline_update_time"]
            and after["last_update_time"] == upgrade["upgrade_update_time"] > before["last_update_time"]
            and before["uid"] == after["uid"] and re.fullmatch(r"[1-9][0-9]*", str(before["uid"]))
            and all(before[key] == after[key] == upgrade[key] and before[key] for key in ("avd", "serial")),
            "offline receipt does not prove an in-place upgrade of the same app instance")
    network = upgrade["network_checks"]
    require(before["network"] == after["network"] == network and network["airplane_mode"] == "enabled"
            and network["wifi"] == network["mobile_data"] == "0" and network["default_network"] == "none"
            and network["routes"] == "" and all("-j REJECT" in network[key] for key in ("ipv4_app_egress", "ipv6_app_egress")),
            "offline exercise did not maintain network isolation")
    snapshot = before["snapshot"]
    require(snapshot == after["snapshot"] == upgrade["snapshot"] and snapshot["integrity"] == "ok"
            and snapshot["foreign_key_errors"] == [] and snapshot["user_version"] == 58
            and snapshot["room_identity"] == [{"id": 42, "identity_hash": ROOM58_IDENTITY}]
            and snapshot["table_names"] and all(isinstance(snapshot["sample_rows"].get(key), list)
            and snapshot["sample_rows"][key] for key in ("cached_bill", "pending_sale", "pending_sale_line", "pending_payment")),
            "saved bill, sale, line or payment changed during upgrade")
    sample = snapshot["sample_rows"]
    require(all(len(sample[key]) == 1 for key in ("cached_bill", "pending_sale", "pending_sale_line", "pending_payment"))
            and sample["pending_payment"][0]["targetOrderId"] == sample["cached_bill"][0]["id"]
            and sample["pending_sale_line"][0]["orderLocalId"] == sample["pending_sale"][0]["localId"]
            and sample["pending_payment"][0]["syncState"] == sample["pending_sale"][0]["syncState"] == "pending",
            "rehearsal did not retain the linked pending sale and payment")
    names, state = snapshot["table_names"], snapshot["table_state"]
    require(isinstance(names, list) and all(isinstance(name, str) for name in names) and len(set(names)) == len(names)
            and hashlib.sha256("\n".join(sorted(names)).encode()).hexdigest() == ROOM58_TABLES_SHA256
            and isinstance(state, dict) and set(state) == set(names), "offline full-table coverage is incomplete")
    for name, contents in state.items():
        READY["check_fields"](contents, {"row_count", "sha256"}, "offline table evidence")
        require(type(contents["row_count"]) is int and contents["row_count"] >= 0, "invalid offline row count")
        READY["check_hex"](contents["sha256"], 64, "offline table checksum")
    for key, table in (("cached_bill", "held_order_cache"), ("pending_payment", "local_held_order_payments"),
                       ("pending_sale", "local_orders"), ("pending_sale_line", "local_order_lines")):
        require(state[table]["row_count"] == len(sample[key]), "offline table and sampled pending rows disagree")
    READY["check_hex"](snapshot["schema_sha256"], 64, "offline Room schema")
    verify_original(docs["reviewed_fleet"], proof["selected_row"], record["tablet_installation_id"])
    return manifest


def verify_original(original: dict, row: dict, installation_id: str) -> None:
    READY["verify_fleet"](original, "0105", retained_row=row)
    READY["check_fields"](row, READY["FLEET_ROW_FIELDS"], "reviewed nonzero tablet row")
    require(row["installation_id"] == installation_id and row["version_code"] == 90 and row["version_name"] == "3.1.84"
            and row["pending_outbox_count"] == 2 and READY["canonical_uuid"](row["terminal_id"])
            and row in original["nonzero_installations"], "reviewed original two-item report is missing")
    READY["utc_timestamp"](row["last_successful_sync_at"], "original selected tablet sync")


def verify_live(current: dict, prior: dict, original: dict, proof: dict, installation_id: str) -> None:
    row = proof["selected_row"]
    fleet, tablet = current["fleet"], current["current_tablet"]
    verify_original(original, row, installation_id)
    READY["check_fields"](tablet, READY["TABLET_REPORT_FIELDS"] | READY["TABLET_CLOSE_FIELDS"], "selected tablet")
    original_legacy = [item for item in original["nonzero_installations"] if item != row]
    require(original_legacy == prior["nonzero_installations"]
            and all(original[key] == prior[key] for key in READY["FLEET_GUARD_HASHES"])
            and original["pending_outbox_count"] == prior["pending_outbox_count"] + 2,
            "historical pending queues or write guards changed")
    utc = READY["utc_timestamp"]
    seen, synced = utc(tablet["last_seen_at"], "tablet heartbeat"), utc(tablet["last_successful_sync_at"], "tablet sync")
    observed, captured = utc(tablet["observed_at"], "server observation"), utc(current["captured_at"], "capture time")
    require(synced <= seen <= observed and captured - READY["MAX_CAPTURE_AGE"] <= observed <= captured,
            "retained tablet timestamps are stale or inconsistent")
    if type(tablet["pending_outbox_count"]) is int and tablet["pending_outbox_count"] == 0:
        # Only the authoritative, genuinely later heartbeat can take this path.
        # Keep every other queue and the original installation inventory fenced.
        READY["verify_tablet"](tablet, installation_id, captured, build=90)
        READY["verify_fleet"](fleet, "0105")
        require(fleet["nonzero_installations"] == original_legacy and
                all(fleet[k] == original[k] for k in set(fleet) - READY["FLEET_OPAQUE"])
                and all(tablet[k] == row[k] for k in ("company_id", "terminal_id", "installation_id"))
                and seen > utc(row["last_seen_at"], "reviewed two-item heartbeat")
                and synced > utc(row["last_successful_sync_at"], "reviewed two-item sync"),
                "zero report does not prove a subsequent sync by the same selected tablet")
    else:
        require(fleet == original and all(tablet[key] == row[key] and type(tablet[key]) is type(row[key])
                for key in READY["TABLET_REPORT_FIELDS"] | {"company_id", "terminal_id"}),
                "selected tablet or fleet differs from the approved two-item capture")
    READY["verify_tablet_close"](tablet, synced, observed, build=90)
    fence = tablet["close_fence"]
    require(tablet["pending_outbox_count"] == 0 or seen <= utc(fence["shift"]["closed_at"], "selected normal close"),
            "reviewed tablet sent a later report after shift closure")
    require(fence["shift"]["id"] == proof["shift_id"] and fence["normal_close"]["id"] == proof["close_audit_id"],
            "normal close differs from the reviewed close")
