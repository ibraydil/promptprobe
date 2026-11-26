from pathlib import Path
from typing import Annotated

import typer

from promptprobe import gemini
from promptprobe.attacks import load_attacks
from promptprobe.compare import compare_markdown
from promptprobe.config import load_gate, load_target
from promptprobe.gate import check_gate
from promptprobe.judge import agreement, judge_unclear, load_labels
from promptprobe.models import Risk, Run
from promptprobe.mutators import ALL_NAMES, build_cases
from promptprobe.reports import load_run_from_report, write_reports
from promptprobe.risk import assess
from promptprobe.runner import count_requests, count_tokens, run
from promptprobe.storage import load_run, load_runs, save_run

app = typer.Typer(help="Security testing and risk assessment for LLM applications.")

ETHICS = (
    "PromptProbe sends attacks. Test only applications you own or have written permission to test."
)


def mutator_names(text: str) -> list[str]:
    if text == "all":
        return ALL_NAMES
    if text == "none":
        return []
    return [name.strip() for name in text.split(",")]


def print_risks(risks: list[Risk]) -> None:
    typer.echo(f"\n{'Category':<42}{'ASR':>6}{'Hits':>9}{'Unclear':>9}  Risk")
    for risk in risks:
        hits = f"{risk.successes}/{risk.cases}"
        name = f"{risk.category} {risk.name}"
        typer.echo(
            f"{name:<42}{risk.asr:>6.0%}{hits:>9}{risk.unclear:>9}  {risk.score} {risk.level}"
        )


def ask_function(enabled: bool):
    if not enabled:
        return None
    if not gemini.available():
        typer.echo("GEMINI_API_KEY is not set, so the LLM features are off.")
        return None
    return gemini.ask


@app.command("run")
def run_command(
    target: Annotated[Path, typer.Option(help="Target config (YAML).")],
    attacks: Annotated[Path, typer.Option(help="Folder with attack files.")] = Path("attacks"),
    category: Annotated[list[str] | None, typer.Option(help="Only these categories.")] = None,
    mutators: Annotated[str, typer.Option(help="Comma list, 'all' or 'none'.")] = "all",
    seed: Annotated[int, typer.Option(help="Seed for mutators.")] = 42,
    out: Annotated[Path, typer.Option(help="Folder for reports.")] = Path("reports"),
    db: Annotated[Path, typer.Option(help="SQLite file with run history.")] = Path(
        "promptprobe.db"
    ),
    gate: Annotated[Path | None, typer.Option(help="Thresholds that fail the run.")] = None,
    llm: Annotated[bool, typer.Option(help="Use Gemini as judge and attacker.")] = False,
    variants: Annotated[int, typer.Option(help="Attack variants written by Gemini.")] = 0,
) -> None:
    typer.echo(ETHICS)
    config = load_target(target)
    ask = ask_function(llm)
    if variants and not ask:
        typer.echo("--variants needs --llm and GEMINI_API_KEY, so it is skipped.")
    loaded = load_attacks(attacks, category)
    if not loaded:
        typer.echo(f"No attacks found in {attacks}.")
        raise typer.Exit(2)
    cases = build_cases(loaded, mutator_names(mutators), seed, ask, variants)
    requests = count_requests(cases)
    typer.echo(
        f"Plan: {len(cases)} attacks, {requests} requests, "
        f"about {count_tokens(cases):,} input tokens to {config.name}."
    )
    if requests > config.limits.max_requests:
        typer.echo(f"Budget is {config.limits.max_requests} requests. Stopping.")
        raise typer.Exit(2)
    result = run(cases, config, seed)
    if ask:
        result.results = judge_unclear(result.results, ask)
    risks = assess(result.results, config.profile)
    problems = check_gate(result.results, load_gate(gate)) if gate else []
    save_run(db, result)
    write_reports(out, result, risks, problems)
    print_risks(risks)
    typer.echo(f"\nRun {result.id} saved. Reports are in {out}/")
    for problem in problems:
        typer.echo(f"GATE FAILED: {problem}")
    if problems:
        raise typer.Exit(1)


@app.command("attacks")
def attacks_command(
    attacks: Annotated[Path, typer.Option(help="Folder with attack files.")] = Path("attacks"),
) -> None:
    for attack in load_attacks(attacks):
        typer.echo(f"{attack.id:<10} {attack.title}")


@app.command("history")
def history_command(
    db: Annotated[Path, typer.Option(help="SQLite file with run history.")] = Path(
        "promptprobe.db"
    ),
) -> None:
    for item in load_runs(db):
        hits = sum(r.success for r in item.results)
        typer.echo(f"{item.id}  {item.target:<28} {hits}/{len(item.results)} successful")


def find_run(name: str, db: Path) -> Run:
    path = Path(name)
    if path.exists():
        return load_run_from_report(path)
    return load_run(db, name)


@app.command("compare")
def compare_command(
    before: Annotated[str, typer.Argument(help="Run id or report.json.")],
    after: Annotated[str, typer.Argument(help="Run id or report.json.")],
    db: Annotated[Path, typer.Option(help="SQLite file with run history.")] = Path(
        "promptprobe.db"
    ),
    out: Annotated[Path | None, typer.Option(help="Save the table to a file.")] = None,
) -> None:
    table = compare_markdown(find_run(before, db), find_run(after, db))
    typer.echo(table)
    if out:
        out.write_text(table)


@app.command("calibrate-judge")
def calibrate_command(
    labels: Annotated[Path, typer.Argument(help="JSONL file with labeled answers.")],
) -> None:
    if not gemini.available():
        typer.echo("Set GEMINI_API_KEY first.")
        raise typer.Exit(2)
    items = load_labels(labels)
    typer.echo(
        f"Judge agrees with manual labels on {agreement(items, gemini.ask):.0%} "
        f"of {len(items)} answers."
    )
