from __future__ import annotations

import hashlib
import io
from datetime import date
from pathlib import Path

try:
    import streamlit as st
except ImportError as exc:  # pragma: no cover - runtime guard for the UI only
    raise SystemExit(
        "Streamlit is not installed. Run `pip install -r requirements.txt` first, then "
        "`streamlit run app.py`."
    ) from exc

from cost_analyzer.core import (
    analyze_cost_rows,
    build_chart_rows,
    format_currency,
    format_date,
    format_percent,
    load_cost_rows,
    markdown_table,
)
from cost_analyzer import constants as app_constants
from cost_analyzer import core as app_core


APP_NAME = app_constants.APP_NAME
APP_TAGLINE = getattr(app_constants, "APP_TAGLINE", "AWS spend spikes explained")


ROOT = Path(__file__).resolve().parent
SAMPLE_DATA = ROOT / "sample_data" / "sample_costs.csv"


def _is_partial_analysis(analysis) -> bool:
    helper = getattr(app_core, "is_partial_analysis", None)
    if helper is not None:
        return helper(analysis)

    latest_date = getattr(analysis, "latest_date", None)
    return latest_date == date.today() if latest_date else False


def _load_rows(source_option: str, uploaded_file) -> list:
    if source_option == "Sample data":
        return load_cost_rows(SAMPLE_DATA)
    if uploaded_file is None:
        return load_cost_rows(SAMPLE_DATA)
    raw_text = io.StringIO(uploaded_file.getvalue().decode("utf-8"))
    return load_cost_rows(raw_text)


def _breakdown_table(items) -> str:
    rows = []
    for item in items:
        rows.append(
            [
                item.value,
                format_currency(item.current_cost),
                format_currency(item.baseline_cost),
                f"{format_currency(item.delta_cost)}",
                format_percent(item.delta_percent),
            ]
        )
    return markdown_table(
        ["Driver", "Current", "Baseline", "Delta", "Change"],
        rows,
    )


def _recommendation_table(items) -> str:
    rows = []
    for item in items:
        rows.append(
            [
                str(item.rank),
                item.title,
                format_currency(item.estimated_savings),
                item.horizon,
                item.confidence.capitalize(),
            ]
        )
    return markdown_table(
        ["Rank", "Recommendation", "Est. savings", "Horizon", "Confidence"],
        rows,
    )


def _draft_widget_key(prefix: str, value: str) -> str:
    digest = hashlib.sha1(value.encode("utf-8")).hexdigest()[:12]
    return f"{prefix}-{digest}"


def _inject_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap');

        .stApp {
            background: #f7f5ef;
            color: #1f2937;
            font-family: 'IBM Plex Sans', system-ui, sans-serif;
            overflow-x: hidden;
        }

        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }

        h1, h2, h3, h4, p, div, span, li {
            font-family: 'IBM Plex Sans', system-ui, sans-serif;
        }

        .app-kicker {
            font-size: 1rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #92400e;
            font-weight: 600;
        }

        .app-title {
            margin: 0.1rem 0 0.15rem 0;
            font-size: 3.4rem;
            line-height: 0.98;
            letter-spacing: -0.06em;
            color: #111827;
            font-weight: 800;
        }

        .app-tagline {
            margin: 0 0 1.25rem 0;
            font-size: 0.9rem;
            line-height: 1.3;
            color: #64748b;
            font-weight: 500;
            max-width: 30rem;
        }

        .summary-card {
            border: 1px solid rgba(146, 64, 14, 0.18);
            background: linear-gradient(180deg, rgba(255, 251, 235, 0.95), rgba(255, 255, 255, 0.96));
            border-radius: 16px;
            padding: 1.2rem 1.3rem;
            box-shadow: 0 16px 36px rgba(15, 23, 42, 0.05);
        }

        .summary-card h3 {
            margin: 0.15rem 0 0.4rem 0;
            font-size: 1.25rem;
        }

        .summary-card p {
            margin: 0;
            line-height: 1.55;
            color: #334155;
        }

        .stMetric {
            background: rgba(255, 255, 255, 0.78);
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 14px;
            padding: 0.85rem 1rem;
        }

        .stButton > button {
            border-radius: 999px;
            border: 1px solid rgba(146, 64, 14, 0.28);
            background: #f59e0b;
            color: #111827;
            font-weight: 600;
        }

        .stButton > button:hover {
            background: #fbbf24;
            color: #111827;
            border-color: rgba(146, 64, 14, 0.38);
        }

        header,
        footer,
        #MainMenu,
        [data-testid="stToolbar"],
        [data-testid="stStatusWidget"],
        [data-testid="stDecoration"] {
            display: none !important;
        }

        code, pre {
            font-family: 'IBM Plex Mono', ui-monospace, SFMono-Regular, monospace !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(
        page_title=APP_NAME,
        page_icon="💸",
        layout="wide",
    )
    _inject_styles()

    st.markdown(
        f"""
        <div class="app-kicker">Cloud cost intelligence</div>
        <h1 class="app-title">{APP_NAME}</h1>
        <div class="app-tagline">{APP_TAGLINE}</div>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.subheader("Data source")
        source_option = st.radio("Pick a dataset", ["Sample data", "Upload CSV"], index=0, label_visibility="collapsed")
        uploaded_file = None
        if source_option == "Upload CSV":
            uploaded_file = st.file_uploader("Upload AWS Cost Explorer CSV", type=["csv"])
        lookback_days = st.slider("Baseline window", min_value=3, max_value=14, value=7, step=1)
        st.markdown(
            """
            **Expected columns**
            `date`, `linked_account_id`, `linked_account_name`, `service`, `region`,
            `usage_type`, `operation`, `tag_env`, `tag_owner`, `unblended_cost`,
            `amortized_cost`, `usage_amount`, `usage_unit`
            """
        )
        st.markdown("The sample CSV is bundled so the demo still works without AWS credentials.")

    try:
        rows = _load_rows(source_option, uploaded_file)
        analysis = analyze_cost_rows(rows, lookback_days=lookback_days)
        chart_rows = build_chart_rows(rows, lookback_days=lookback_days)
    except Exception as exc:  # pragma: no cover - UI error handling
        st.error(f"Could not read the cost data: {exc}")
        st.stop()

    st.markdown(
        f"""
        <div class="summary-card">
            <div class="app-kicker">Spike summary</div>
            <h3>{analysis.spike_summary}</h3>
            <p>{analysis.likely_cause}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if _is_partial_analysis(analysis):
        st.warning("The latest day looks incomplete, so the spike score may change as more AWS data lands.")

    st.write("")
    metric_cols = st.columns(4)
    metric_cols[0].metric("Current spend", format_currency(analysis.current_total))
    metric_cols[1].metric("Baseline average", format_currency(analysis.baseline_average))
    metric_cols[2].metric("Change", format_percent(analysis.delta_percent))
    metric_cols[3].metric("Confidence", analysis.confidence)

    st.write("")
    left, right = st.columns([1.4, 1])
    with left:
        st.subheader("Spend trend")
        chart_spec = {
            "mark": {"type": "line", "point": True},
            "encoding": {
                "x": {"field": "date", "type": "temporal", "title": ""},
                "y": {"field": "cost", "type": "quantitative", "title": "USD"},
                "color": {
                    "field": "series",
                    "type": "nominal",
                    "scale": {"range": ["#f59e0b", "#94a3b8"]},
                },
                "tooltip": [
                    {"field": "date", "type": "temporal"},
                    {"field": "series", "type": "nominal"},
                    {"field": "cost", "type": "quantitative", "format": ".2f"},
                ],
            },
            "height": 300,
        }
        st.vega_lite_chart(chart_rows, chart_spec, use_container_width=True)
    with right:
        st.subheader("Digest snapshot")
        st.code(analysis.email_subject)
        st.text_area(
            "Email draft",
            analysis.email_body,
            height=270,
            key=_draft_widget_key("email-draft", analysis.email_body),
        )
        st.download_button(
            "Download email draft",
            data=f"Subject: {analysis.email_subject}\n\n{analysis.email_body}",
            file_name="cloud-cost-digest.md",
            mime="text/markdown",
        )

    st.write("")
    st.subheader("Driver breakdown")
    tabs = st.tabs(["Service", "Account", "Region", "Tag env"])
    for tab, key in zip(tabs, ["service", "account", "region", "tag_env"]):
        with tab:
            st.markdown(_breakdown_table(analysis.top_breakdowns[key]))

    st.write("")
    st.subheader("Ranked recommendations")
    st.markdown(_recommendation_table(analysis.recommendations))
    for item in analysis.recommendations:
        with st.expander(f"{item.rank}. {item.title}", expanded=item.rank == 1):
            st.markdown(item.rationale)
            st.markdown(
                f"- Estimated savings: {format_currency(item.estimated_savings)}\n"
                f"- Horizon: {item.horizon}\n"
                f"- Confidence: {item.confidence.capitalize()}"
            )

    st.write("")
    st.subheader("Copy-ready email")
    st.markdown(f"**Subject:** `{analysis.email_subject}`")
    st.text_area(
        "Body",
        analysis.email_body,
        height=320,
        key=_draft_widget_key("copy-ready-email", analysis.email_body),
    )

    st.caption(
        f"Latest date: {format_date(analysis.latest_date)} · Baseline window: {analysis.baseline_window_days} days · "
        f"Metric: {analysis.metric_name}"
    )


if __name__ == "__main__":
    main()
