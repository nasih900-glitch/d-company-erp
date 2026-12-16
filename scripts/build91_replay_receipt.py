#!/usr/bin/env python3
"""Produce the Build 91 replay evidence from the protected release backend JUnit report."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
from xml.etree import ElementTree

CASES = {
    "test_gaming_tariff_pos_e2e.test_retained_build90_send_and_payment_retry_create_one_order_and_settlement",
    "test_gaming_phase2_contracts.test_server_recovery_probe_with_plausible_unproven_history_stays_ambiguous",
    "test_gaming_phase2_contracts.test_offline_stop_uses_exact_tap_time_and_replays_once",
    "test_pos_split_payment_bundle.test_payment_bundle_endpoint_is_atomic_replay_safe_and_claim_scoped",
}


def verify_receipt(row: dict) -> None:
    if (set(row) != {"schema_version", "git_sha", "workflow_run_id", "workflow_run_attempt", "junit_sha256", "passed"}
            or type(row["schema_version"]) is not int or row["schema_version"] != 1
            or row["passed"] != sorted(CASES) or not re.fullmatch(r"[0-9a-f]{40}", row["git_sha"])
            or not re.fullmatch(r"[0-9a-f]{64}", row["junit_sha256"])
            or not all(re.fullmatch(r"[1-9][0-9]*", row[k]) for k in ("workflow_run_id", "workflow_run_attempt"))):
        raise ValueError("Invalid protected Build 91 replay receipt")


def produce(path: Path, revision: str, run_id: str, attempt: str) -> dict:
    raw = path.read_bytes()
    root = ElementTree.fromstring(raw)
    if root.tag not in {"testsuite", "testsuites"} or list(root.iter("failure")) or list(root.iter("error")):
        raise ValueError("Backend JUnit suite did not pass")
    passed = []
    for case in root.iter("testcase"):
        name = case.attrib.get("classname", "").rsplit(".", 1)[-1] + "." + case.attrib.get("name", "")
        if name in CASES:
            if any(child.tag in {"failure", "error", "skipped"} for child in case):
                raise ValueError("Required replay case did not pass: " + name)
            passed.append(name)
    row = {"schema_version": 1, "git_sha": revision, "workflow_run_id": run_id, "workflow_run_attempt": attempt,
           "junit_sha256": hashlib.sha256(raw).hexdigest(), "passed": sorted(passed)}
    verify_receipt(row)
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("revision")
    parser.add_argument("run_id")
    parser.add_argument("attempt")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(produce(args.report, args.revision, args.run_id, args.attempt), sort_keys=True) + "\n")
