"""Hosted setup failures must preserve compilation and test failure gates."""

import os
from pathlib import Path
import subprocess

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
MARKER_FAILURE = (
    "Plugin Repositories (could not resolve plugin artifact "
    "'org.jetbrains.kotlin.android:org.jetbrains.kotlin.android.gradle.plugin:2.0.21')"
)


def run_gradle(tmp_path: Path, mode: str) -> subprocess.CompletedProcess[str]:
    source = (ROOT / "scripts/run_android_instrumentation_ci.sh").read_text()
    function = source[source.index("run_gradle_ci() {"):source.index('\nif [[ "${1:-}" ==')]
    gradlew = tmp_path / "gradlew"
    gradlew.write_text(
        '#!/bin/bash\nset -eu\nprintf "%s\\n" "$*" >> "$TRACE"\n'
        'if [[ "$MODE" == retry && $(wc -l < "$TRACE") -gt 1 ]]; then exit 0; fi\n'
        'if [[ "$MODE" == test ]]; then echo "There were failing tests"; exit 17; fi\n'
        'printf "%s\\n" "$MARKER_FAILURE"\nexit 23\n'
    )
    gradlew.chmod(0o700)
    return subprocess.run(
        ["bash", "-c", 'set -Eeuo pipefail; diagnostics_dir="$PWD"; '
         + function + '\nsleep() { :; }; run_gradle_ci :app:assembleDebug'],
        cwd=tmp_path,
        env={**os.environ, "TRACE": str(tmp_path / "trace"), "MODE": mode, "MARKER_FAILURE": MARKER_FAILURE},
        capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize(("mode", "expected_status", "attempts"), [
    ("retry", 0, 2), ("exhausted", 23, 3), ("test", 17, 1),
])
def test_only_pinned_marker_resolution_is_retried(tmp_path, mode, expected_status, attempts):
    result = run_gradle(tmp_path, mode)
    assert result.returncode == expected_status, result.stderr
    calls = (tmp_path / "trace").read_text().splitlines()
    assert len(calls) == attempts
    assert "--refresh-dependencies" not in calls[0]
    assert all("--refresh-dependencies" in call for call in calls[1:])
    assert all(":app:assembleDebug" in call for call in calls)
    assert len(list(tmp_path.glob("gradle-resolution-*"))) == attempts


def test_package_step_uses_only_existing_ubuntu_sources_and_keeps_authentication():
    for name, job in (("ci.yml", "backend"), ("release.yml", "coordinated-release-gates")):
        workflow = yaml.safe_load((ROOT / ".github/workflows" / name).read_text())
        step = next(step for step in workflow["jobs"][job]["steps"]
                    if step.get("name") == "Install physical-audit contract prerequisites")
        script = step["run"]
        assert "ubuntu_sources=/etc/apt/sources.list.d/ubuntu.sources" in script
        assert "test -f" in script and "test ! -L" in script
        assert '"Dir::Etc::sourcelist=$ubuntu_sources"' in script
        assert "Dir::Etc::sourceparts=-" in script
        assert "APT::Update::Error-Mode=any" in script
        assert "Acquire::Retries=2" in script
        assert script.count('"${apt_options[@]}"') == 2
        assert "--allow-unauthenticated" not in script
        assert "trusted=yes" not in script
        assert "|| true" not in script
