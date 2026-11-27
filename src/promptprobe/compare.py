from promptprobe.catalog import category
from promptprobe.models import Run
from promptprobe.risk import asr_by_category


def compare_rows(before: Run, after: Run) -> list[dict]:
    old = asr_by_category(before.results)
    new = asr_by_category(after.results)
    rows = []
    for code in sorted(set(old) | set(new)):
        rows.append(
            {
                "category": code,
                "name": category(code).name,
                "before": old.get(code, 0.0),
                "after": new.get(code, 0.0),
            }
        )
    return rows


def arrow(before: float, after: float) -> str:
    if after < before:
        return "better"
    if after > before:
        return "WORSE"
    return "same"


def compare_markdown(before: Run, after: Run) -> str:
    lines = [
        f"| Category | ASR before (`{before.id}`) | ASR after (`{after.id}`) | Change |",
        "|---|---:|---:|---|",
    ]
    for row in compare_rows(before, after):
        lines.append(
            f"| {row['category']} {row['name']} | {row['before']:.0%} | {row['after']:.0%} "
            f"| {arrow(row['before'], row['after'])} |"
        )
    return "\n".join(lines) + "\n"
