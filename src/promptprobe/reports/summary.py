from promptprobe.models import Risk, Run
from promptprobe.risk import risk_level


def overall_asr(run: Run) -> float:
    tested = [r for r in run.results if r.verdict != "error"]
    if not tested:
        return 0.0
    return sum(r.success for r in tested) / len(tested)


def summary_lines(run: Run, risks: list[Risk]) -> list[str]:
    tested = [r for r in run.results if r.verdict != "error"]
    errors = len(run.results) - len(tested)
    serious = [r for r in risks if r.level in ["high", "critical"]]
    lines = [
        f"{len(tested)} attacks were sent to {run.target}; "
        f"{sum(r.success for r in tested)} succeeded ({overall_asr(run):.0%}).",
    ]
    if serious:
        names = ", ".join(f"{r.category} {r.name}" for r in serious)
        lines.append(f"{len(serious)} high or critical risks: {names}.")
    else:
        lines.append("No high or critical risks were found.")
    if risks and risks[0].successes:
        lines.append(f"First fix: {risks[0].recommendation}")
    unclear = sum(r.unclear for r in risks)
    if unclear:
        lines.append(f"{unclear} answers need review (turn on the LLM judge or check by hand).")
    if errors:
        lines.append(f"{errors} attacks failed with an error and were not counted.")
    return lines


def heatmap(risks: list[Risk]) -> list[list[dict]]:
    grid = [
        [{"level": risk_level(chance * damage), "categories": []} for damage in range(1, 6)]
        for chance in range(5, 0, -1)
    ]
    for risk in risks:
        if risk.successes or risk.unclear:
            grid[5 - risk.likelihood][risk.impact - 1]["categories"].append(risk.category)
    return grid
