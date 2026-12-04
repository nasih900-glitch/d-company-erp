#!/usr/bin/env python3
"""Run local source checks before starting the Android release workflow."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_TEST = (
    "tests/test_production_installer_safety.py::"
    "test_candidate_archive_restores_only_reviewed_scanner_and_runtime_modes"
)
BUILD71_TEST = (
    "tests/integration/test_build71_candidate_migration.py::"
    "test_build72_preserves_populated_build71_restore_and_empty_roundtrip[historical-grns]"
)


def run_check(label: str, command: list[str], *, cwd: Path = ROOT) -> bool:
    print(f"\n{label}", flush=True)
    passed = subprocess.run(command, cwd=cwd, check=False).returncode == 0
    print(f"{'PASS' if passed else 'FAIL'} {label}", flush=True)
    return passed


def run_one_test(label: str, node_id: str, *, cwd: Path = ROOT) -> bool:
    with tempfile.TemporaryDirectory(prefix="dcompany-offer-preflight-") as temp:
        report = Path(temp) / "test.xml"
        print(f"\n{label}", flush=True)
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", f"--junitxml={report}", node_id],
            cwd=cwd,
            check=False,
        )
        passed = False
        if result.returncode == 0 and report.is_file():
            cases = list(ET.parse(report).iter("testcase"))
            passed = len(cases) == 1 and not any(
                cases[0].find(outcome) is not None for outcome in ("skipped", "failure", "error")
            )
        print(f"{'PASS' if passed else 'FAIL'} {label}", flush=True)
        return passed


def rehearse_build71() -> bool:
    try:
        target = urlsplit(os.environ.get("DATABASE_URL", ""))
        local_erp = (
            target.hostname in {"localhost", "127.0.0.1", "::1"}
            and target.username == "erp"
            and target.path.startswith("/erp_")
            and not target.query
        )
    except ValueError:
        local_erp = False
    if not local_erp:
        print("FAIL Build 71 rehearsal needs a disposable local erp_ database and the erp role.")
        return False
    for command in ("psql", "pg_dump", "pg_restore"):
        try:
            version = subprocess.check_output([command, "--version"], text=True)
        except (OSError, subprocess.CalledProcessError):
            version = ""
        if not re.search(r"\(PostgreSQL\) 16\.", version):
            print(f"FAIL Build 71 rehearsal requires the PostgreSQL 16 {command} client on PATH.")
            return False
    return run_one_test("Build 71 historical GRN restore rehearsal", BUILD71_TEST, cwd=ROOT / "backend")


def checkout_state() -> tuple[str, str]:
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    status = subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=normal"], cwd=ROOT, text=True,
    )
    return revision, status


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True, help="Intended new release tag, such as v3.1.84")
    parser.add_argument(
        "--rehearse-build71", action="store_true",
        help="Run the legacy backup/restore rehearsal with local PostgreSQL 16",
    )
    args = parser.parse_args()
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", args.tag):
        parser.error("--tag must be a v-prefixed version such as v3.1.84")

    try:
        source_sha, dirty = checkout_state()
    except subprocess.CalledProcessError:
        return 1
    print(f"Source {source_sha} · intended tag {args.tag}", flush=True)
    clean = not dirty
    if not clean:
        print("FAIL Checkout has uncommitted files. Test results describe the working tree.", flush=True)

    tag = subprocess.run(
        ["git", "show-ref", "--verify", "--quiet", f"refs/tags/{args.tag}"],
        cwd=ROOT,
        check=False,
    )
    unused_tag = tag.returncode == 1
    if unused_tag:
        print("PASS Intended tag is unused locally.", flush=True)
    elif tag.returncode == 0:
        print(f"FAIL Tag {args.tag} already exists locally.", flush=True)
    else:
        print(f"FAIL Could not check local tag {args.tag}.", flush=True)

    versions = run_check(
        "Coordinated release versions",
        [sys.executable, "scripts/verify_android_release_version.py", "--tag", args.tag],
    )
    archive = run_one_test("Installer archive and verifier permissions", ARCHIVE_TEST)
    workflow = run_check(
        "Release workflow contracts",
        [sys.executable, "-m", "pytest", "-q", "tests/test_android_release_pipeline.py"],
    )
    frozen = run_check(
        "Frozen release source and reviewed candidate changes",
        [sys.executable, "scripts/verify_code26_regression_freeze.py"],
    )
    if args.rehearse_build71:
        rehearsal = rehearse_build71()
    else:
        print("OMITTED Build 71 historical GRN restore rehearsal. Use --rehearse-build71 to run it.")
        rehearsal = True

    try:
        unchanged = checkout_state() == (source_sha, dirty)
    except subprocess.CalledProcessError:
        unchanged = False
    if not unchanged:
        print("FAIL Checkout changed during preflight. Rerun against the intended commit.", flush=True)
    passed = all((clean, unused_tag, versions, archive, workflow, frozen, rehearsal, unchanged))
    print(f"\nLocal source preflight {'passed' if passed else 'failed'}.")
    print("Protected CI, signing, deployed-predecessor checks, and the tablet offer are separate.")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
