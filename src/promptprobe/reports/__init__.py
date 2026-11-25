import json
from pathlib import Path

from jinja2 import Environment, PackageLoader

from promptprobe.models import Risk, Run
from promptprobe.reports.sarif import to_sarif
from promptprobe.reports.summary import heatmap, summary_lines

html_templates = Environment(loader=PackageLoader("promptprobe.reports"), autoescape=True)
text_templates = Environment(loader=PackageLoader("promptprobe.reports"), autoescape=False)


def context(run: Run, risks: list[Risk], problems: list[str]) -> dict:
    return {
        "run": run,
        "risks": risks,
        "problems": problems,
        "summary": summary_lines(run, risks),
        "heatmap": heatmap(risks),
    }


def render_html(run: Run, risks: list[Risk], problems: list[str]) -> str:
    return html_templates.get_template("report.html.j2").render(context(run, risks, problems))


def render_markdown(run: Run, risks: list[Risk], problems: list[str]) -> str:
    return text_templates.get_template("report.md.j2").render(context(run, risks, problems))


def render_json(run: Run, risks: list[Risk], problems: list[str]) -> str:
    data = {
        "run": run.model_dump(mode="json"),
        "risks": [risk.model_dump(mode="json", exclude={"examples"}) for risk in risks],
        "gate_problems": problems,
    }
    return json.dumps(data, indent=2, ensure_ascii=False)


def load_run_from_report(path: Path) -> Run:
    return Run.model_validate(json.loads(path.read_text())["run"])


def write_reports(folder: Path, run: Run, risks: list[Risk], problems: list[str]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "report.html").write_text(render_html(run, risks, problems))
    (folder / "report.md").write_text(render_markdown(run, risks, problems))
    (folder / "report.json").write_text(render_json(run, risks, problems))
    (folder / "report.sarif").write_text(json.dumps(to_sarif(run, risks), indent=2))
