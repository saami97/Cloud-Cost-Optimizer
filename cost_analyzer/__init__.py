"""SpendLens package."""

from .constants import APP_NAME, APP_TAGLINE
from .core import (
    AnalysisResult,
    CostRow,
    DriverBreakdown,
    Recommendation,
    analyze_cost_rows,
    build_chart_rows,
    format_currency,
    format_date,
    format_percent,
    load_cost_rows,
    markdown_table,
)

__all__ = [
    "AnalysisResult",
    "APP_NAME",
    "APP_TAGLINE",
    "CostRow",
    "DriverBreakdown",
    "Recommendation",
    "analyze_cost_rows",
    "build_chart_rows",
    "format_currency",
    "format_date",
    "format_percent",
    "load_cost_rows",
    "markdown_table",
]
