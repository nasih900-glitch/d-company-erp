"""Local preflight must distinguish skipped and passed rehearsal tests."""

from pathlib import Path
import subprocess
import sys

import pytest

from scripts import run_offer_preflight as preflight


@pytest.mark.parametrize("result_node", ["", "<skipped/>", "<failure/>", "<error/>"])
def test_single_named_test_requires_a_completed_pass(monkeypatch, result_node):
    def run(command, **kwargs):
        report_path = next(argument.split("=", 1)[1] for argument in command
                           if argument.startswith("--junitxml="))
        Path(report_path).write_text(
            f"<testsuites><testsuite><testcase>{result_node}</testcase></testsuite></testsuites>",
            encoding="utf-8",
        )
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(preflight.subprocess, "run", run)
    assert preflight.run_one_test("Check", "test_file.py::test_name") is (not result_node)


@pytest.mark.parametrize("url", ["", "postgresql://erp@db.example.test/erp_qa", "postgresql://postgres@127.0.0.1/erp_qa"])
def test_rehearsal_requires_an_explicit_throwaway_database(monkeypatch, capsys, url):
    monkeypatch.setenv("DATABASE_URL", url)
    assert preflight.rehearse_build71() is False
    assert "disposable local erp_ database and the erp role" in capsys.readouterr().out


def test_preflight_refuses_a_checkout_that_changed_during_checks(monkeypatch, capsys):
    snapshots = iter([("original", ""), ("new", "")])
    monkeypatch.setattr(sys, "argv", ["run_offer_preflight.py", "--tag", "v3.1.82"])
    monkeypatch.setattr(preflight, "checkout_state", lambda: next(snapshots))
    monkeypatch.setattr(preflight, "run_check", lambda *args, **kwargs: True)
    monkeypatch.setattr(preflight, "run_one_test", lambda *args, **kwargs: True)
    monkeypatch.setattr(subprocess, "run", lambda cmd, **kwargs: subprocess.CompletedProcess(cmd, 1))

    assert preflight.main() == 1
    assert "Checkout changed during preflight" in capsys.readouterr().out
