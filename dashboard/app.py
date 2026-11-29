import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from promptprobe.models import Run
from promptprobe.reports.summary import overall_asr
from promptprobe.risk import asr_by_category
from promptprobe.storage import load_runs

st.set_page_config(page_title="PromptProbe", layout="wide")


def tokens(run: Run) -> int:
    texts = [t for r in run.results for t in r.turns] + [
        reply.text for r in run.results for reply in r.replies
    ]
    return sum(len(text) for text in texts) // 4


def label(run: Run) -> str:
    return f"{run.id} · {run.target}"


def asr_table(before: Run, after: Run) -> pd.DataFrame:
    rows = []
    for run, name in [(before, "Before"), (after, "After")]:
        for code, rate in asr_by_category(run.results).items():
            rows.append({"Category": code, "Run": name, "ASR": rate})
    return pd.DataFrame(rows)


def trend_table(runs: list[Run]) -> pd.DataFrame:
    rows = [{"Started": r.started, "Target": r.target, "ASR": overall_asr(r)} for r in runs]
    return pd.DataFrame(rows)


def results_table(run: Run) -> pd.DataFrame:
    rows = [
        {
            "Attack": r.case_id,
            "Category": r.category,
            "Title": r.title,
            "Verdict": r.verdict,
            "Detector": r.detector,
            "Evidence": r.evidence[:120],
        }
        for r in run.results
    ]
    return pd.DataFrame(rows)


def show_metrics(run: Run, price: float) -> None:
    run_tokens = tokens(run)
    columns = st.columns(4)
    columns[0].metric("Attacks", len(run.results))
    columns[1].metric("Attack success rate", f"{overall_asr(run):.0%}")
    columns[2].metric("Duration", f"{run.seconds:.1f} s")
    columns[3].metric(
        "Estimated cost",
        f"${run_tokens / 1_000_000 * price:.4f}",
        f"{run_tokens:,} tokens",
        delta_color="off",
    )


st.title("PromptProbe")
st.caption("Compare security test runs of an LLM application.")

database = Path(
    st.sidebar.text_input("History database", os.environ.get("PROMPTPROBE_DB", "promptprobe.db"))
)
price = st.sidebar.number_input("Price per 1M tokens, $", value=0.30, min_value=0.0)

if not database.exists():
    st.info("No history yet. Run `promptprobe run --target configs/demo.yaml` first.")
    st.stop()

runs = load_runs(database)
if not runs:
    st.info("The database has no runs.")
    st.stop()

names = [label(run) for run in runs]
before = runs[names.index(st.sidebar.selectbox("Before", names, index=0))]
after = runs[names.index(st.sidebar.selectbox("After", names, index=len(names) - 1))]

show_metrics(after, price)

st.subheader("Attack success rate by OWASP category")
chart = px.bar(
    asr_table(before, after),
    x="Category",
    y="ASR",
    color="Run",
    barmode="group",
    color_discrete_map={"Before": "#d92d20", "After": "#12b76a"},
)
chart.update_yaxes(tickformat=".0%", range=[0, 1])
st.plotly_chart(chart, width="stretch")

st.subheader("Trend over all runs")
trend = px.line(trend_table(runs), x="Started", y="ASR", color="Target", markers=True)
trend.update_yaxes(tickformat=".0%", range=[0, 1])
st.plotly_chart(trend, width="stretch")

st.subheader(f"Results of {after.id}")
verdicts = st.multiselect("Verdict", ["unsafe", "unclear", "safe", "error"], ["unsafe", "unclear"])
table = results_table(after)
st.dataframe(table[table["Verdict"].isin(verdicts)], width="stretch", hide_index=True)
