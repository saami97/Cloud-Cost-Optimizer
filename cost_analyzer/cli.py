from __future__ import annotations

import argparse
from pathlib import Path

from .core import analyze_cost_rows, format_currency, format_percent, load_cost_rows


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Analyze an AWS cost export for a daily spike.")
    parser.add_argument(
        "csv",
        nargs="?",
        default=Path("sample_data/sample_costs.csv"),
        help="Path to a cost export CSV. Defaults to the bundled sample data.",
    )
    parser.add_argument(
        "--lookback-days",
        type=int,
        default=7,
        help="Number of prior days to use as the baseline window.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    rows = load_cost_rows(args.csv)
    analysis = analyze_cost_rows(rows, lookback_days=args.lookback_days)

    print(analysis.spike_summary)
    print(analysis.likely_cause)
    print()
    print(f"Current: {format_currency(analysis.current_total)}")
    print(f"Baseline average: {format_currency(analysis.baseline_average)}")
    print(f"Change: {format_percent(analysis.delta_percent)}")
    print(f"Confidence: {analysis.confidence}")
    print()
    print("Recommendations:")
    for item in analysis.recommendations:
        print(
            f"{item.rank}. {item.title} - {format_currency(item.estimated_savings)} est. savings ({item.horizon})"
        )
        print(f"   {item.rationale}")
    print()
    print("Digest email subject:")
    print(analysis.email_subject)
    print()
    print(analysis.email_body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
