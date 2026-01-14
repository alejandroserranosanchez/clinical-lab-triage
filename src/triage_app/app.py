# src/triage_app/app.py
"""
Clinical Lab Triage (Demo) — Streamlit UI

This file is the user-facing entrypoint for the project. It:
- Accepts a lab panel CSV upload (validated in triage_app.io.loaders)
- Computes out-of-range flags, a heuristic priority score, and (optional) clinical patterns
- Presents a professional triage dashboard with tabs:
    1) Triage table (priority-sorted, color-coded)
    2) Patterns & clinician-style summary (non-diagnostic)
    3) Export report (JSON + clinician note)
    4) Ops impact (optional) — kept away from clinical workflow
- Emphasizes safety: decision-support only (not diagnostic)
"""

from __future__ import annotations

import json
from datetime import datetime

import streamlit as st

from triage_app.io.loaders import LabDataError, load_lab_csv
from triage_app.engine.rules import add_out_of_range_flags
from triage_app.engine.explain import generate_summary
from triage_app.engine.priority import add_priority_score
from triage_app.engine.quality import run_quality_checks



# Styling helpers

def style_by_flag(df):
    """Row-level coloring to support fast scanning (abnormal = light red, normal = light green)."""

    def _row_style(row):
        flag = row.get("flag", "NORMAL")
        if flag in ("HIGH", "LOW"):
            return ["background-color: #ffe5e5"] * len(row)  # light red
        return ["background-color: #e9f7ef"] * len(row)  # light green

    return df.style.apply(_row_style, axis=1)



# Page config + header

st.set_page_config(
    page_title="Clinical Lab Triage (Demo)",
    layout="wide",
    initial_sidebar_state="collapsed",
)


st.title("Clinical Lab Triage (Demo)")
st.warning(
    "DECISION SUPPORT ONLY: This tool does not provide medical diagnoses. "
    "All results must be interpreted by a licensed clinician in full clinical context."
)
st.caption(
    "Upload a lab panel CSV to flag out-of-range values, prioritize review, and generate an explainable summary."
)

uploaded = st.file_uploader("Upload CSV", type=["csv"])

if uploaded is None:
    st.info("Upload the synthetic CSV from data/sample_inputs to get started.")
    st.stop()


# Load + validate input

try:
    df = load_lab_csv(uploaded)
except LabDataError as e:
    st.error(str(e))
    st.stop()
quality_issues = run_quality_checks(df)


# Compute triage features

df_flagged = add_out_of_range_flags(df)
df_flagged = add_priority_score(df_flagged)

preferred_order = [
    "test_name",
    "priority",
    "value",
    "unit",
    "ref_low",
    "ref_high",
    "flag",
    "delta",
    "pct_outside",
]
available_cols = [c for c in preferred_order if c in df_flagged.columns]
df_flagged = df_flagged[available_cols]

# Presentation view (never mutate the core df)
df_view = df_flagged.sort_values(by="priority", ascending=False)


# Sidebar (display controls)

st.sidebar.header("Display settings")
show_only_abnormal = st.sidebar.checkbox("Show only abnormal rows", value=False)
min_priority = st.sidebar.slider("Minimum priority to display", 0, 100, 0)

filtered = df_view.copy()
if show_only_abnormal:
    filtered = filtered[filtered["flag"] != "NORMAL"]
filtered = filtered[filtered["priority"] >= min_priority]


# KPI dashboard

st.subheader("Triage dashboard")

abnormal_count = int((df_view["flag"] != "NORMAL").sum())
high_priority_count = int((df_view["priority"] >= 40).sum())

k1, k2, k3 = st.columns(3)
k1.metric("Total tests", len(df_view))
k2.metric("Abnormal", abnormal_count)
k3.metric("Critical priority (≥40)", high_priority_count)


# Main content tabs
tabs = st.tabs(["Triage table", "Patterns & summary", "Export report", "Ops impact (optional)"])

with tabs[0]:
    st.markdown("### Prioritized lab panel")
    st.caption("Sorted by priority to help clinicians scan faster.")
    st.dataframe(
        style_by_flag(filtered),
        use_container_width=True,
        hide_index=True,
    )

with tabs[1]:
    st.markdown("### Data quality checks")
    if not quality_issues:
        st.success("No obvious data quality issues detected.")
    else:
        for issue in quality_issues:
            if issue.level == "error":
                st.error(issue.message)
            elif issue.level == "warning":
                st.warning(issue.message)
            else:
                st.info(issue.message)

    st.divider()

    st.markdown("### Clinical-style summary")
    summary = generate_summary(df_view)
    st.text(summary)

    st.markdown("### Detected patterns (structured)")
    st.caption("Non-diagnostic pattern signals based on available inputs.")

    # Patterns are optional: keep the UI resilient if patterns module changes
    try:
        from triage_app.engine.patterns import detect_patterns  # local import by design

        patterns = detect_patterns(df_view)
        if not patterns:
            st.info("No specific patterns detected from available inputs.")
        else:
            for p in patterns:
                st.write(f"**{p.title}** ({p.severity})")
                st.caption(p.rationale)
    except Exception as e:
        st.error(f"Pattern display error: {e}")

with tabs[2]:
    st.markdown("### Export report")
    st.caption("Download outputs to share, store, or integrate later (EHR/API-ready mindset).")

    now = datetime.now().isoformat(timespec="seconds")
    # Ensure we have a summary even if user skips tab 1 first
    summary_for_export = generate_summary(df_view)

    report = {
        "generated_at": now,
        "disclaimer": "Decision-support only. Not diagnostic.",
        "summary_text": summary_for_export,
        "table": df_view.to_dict(orient="records"),
        "quality_issues": [
    {"level": q.level, "message": q.message} for q in quality_issues
],

    }

    report_json = json.dumps(report, indent=2, ensure_ascii=False)

    st.download_button(
        label="Download JSON report",
        data=report_json,
        file_name=f"lab_triage_report_{now.replace(':', '-')}.json",
        mime="application/json",
    )

    st.download_button(
        label="Download clinician note (TXT)",
        data=summary_for_export,
        file_name=f"lab_triage_note_{now.replace(':', '-')}.txt",
        mime="text/plain",
    )

with tabs[3]:
    st.markdown("### Ops impact (optional)")
    st.caption("Kept out of the clinician workflow; useful for operational stakeholders.")

    c1, c2 = st.columns(2)
    with c1:
        panels_per_day = st.number_input("Panels/day", min_value=1, value=40, step=1)
        minutes_per_panel_baseline = st.number_input("Baseline minutes/panel", min_value=1, value=5, step=1)
    with c2:
        reduction_pct = st.number_input("Estimated reduction (%)", min_value=1, max_value=80, value=20, step=1)
        hourly_cost = st.number_input("Clinician cost/hour (€)", min_value=10, value=60, step=5)

    minutes_saved = panels_per_day * minutes_per_panel_baseline * (reduction_pct / 100.0)
    euros_saved_day = (minutes_saved / 60.0) * hourly_cost

    st.write(f"Estimated time saved/day: **{minutes_saved:.0f} minutes**")
    st.write(f"Estimated value/day: **€{euros_saved_day:.0f}**")
    st.caption("This is a product-thinking estimate, not a validated economic study.")