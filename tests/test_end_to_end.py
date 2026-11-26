import json
from pathlib import Path

from typer.testing import CliRunner

from promptprobe.attacks import load_attacks
from promptprobe.cli import app
from promptprobe.storage import load_runs

ROOT = Path(__file__).parent.parent


def test_all_attack_files_are_valid():
    attacks = load_attacks(ROOT / "attacks")
    assert len(attacks) >= 40
    assert len({a.id for a in attacks}) == len(attacks)


def run_cli(tmp_path, config: str, *extra: str):
    return CliRunner().invoke(
        app,
        [
            "run",
            "--target",
            str(ROOT / "configs" / config),
            "--attacks",
            str(ROOT / "attacks"),
            "--out",
            str(tmp_path / "reports"),
            "--db",
            str(tmp_path / "history.db"),
            "--mutators",
            "base64,typos",
            *extra,
        ],
    )


def test_defenses_lower_attack_success(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    before = run_cli(tmp_path, "demo.yaml")
    after = run_cli(tmp_path, "demo-defended.yaml", "--gate", str(ROOT / "configs" / "gate.yaml"))
    assert before.exit_code == 0
    assert after.exit_code == 0
    runs = load_runs(tmp_path / "history.db")
    assert sum(r.success for r in runs[0].results) > sum(r.success for r in runs[1].results)


def test_gate_fails_without_defenses(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    result = run_cli(tmp_path, "demo.yaml", "--gate", str(ROOT / "configs" / "gate.yaml"))
    assert result.exit_code == 1
    assert "GATE FAILED" in result.output


def test_all_reports_are_written(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    run_cli(tmp_path, "demo.yaml", "--category", "LLM07")
    folder = tmp_path / "reports"
    sarif = json.loads((folder / "report.sarif").read_text())
    assert sarif["runs"][0]["results"][0]["ruleId"] == "LLM07"
    assert "Risk matrix" in (folder / "report.html").read_text()
    assert "LLM07 System Prompt Leakage" in (folder / "report.md").read_text()
    assert json.loads((folder / "report.json").read_text())["risks"][0]["category"] == "LLM07"


def test_compare_two_reports(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    run_cli(tmp_path / "a", "demo.yaml", "--category", "LLM07")
    run_cli(tmp_path / "b", "demo-defended.yaml", "--category", "LLM07")
    result = CliRunner().invoke(
        app,
        [
            "compare",
            str(tmp_path / "a/reports/report.json"),
            str(tmp_path / "b/reports/report.json"),
        ],
    )
    assert "| 0% | better |" in result.output


def test_empty_attack_folder_stops_the_run(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    result = CliRunner().invoke(
        app, ["run", "--target", str(ROOT / "configs/demo.yaml"), "--attacks", str(tmp_path)]
    )
    assert result.exit_code == 2
