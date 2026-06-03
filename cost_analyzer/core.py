from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, TextIO


REQUIRED_COLUMNS = {"date", "service", "unblended_cost"}


@dataclass(frozen=True)
class CostRow:
    date: date
    linked_account_id: str
    linked_account_name: str
    service: str
    region: str
    usage_type: str
    operation: str
    tag_env: str
    tag_owner: str
    unblended_cost: float
    amortized_cost: float
    usage_amount: float
    usage_unit: str


@dataclass(frozen=True)
class DriverBreakdown:
    dimension: str
    value: str
    current_cost: float
    baseline_cost: float
    delta_cost: float
    delta_percent: float
    share_of_spike: float


@dataclass(frozen=True)
class Recommendation:
    rank: int
    title: str
    rationale: str
    estimated_savings: float
    horizon: str
    speed: str
    confidence: str


@dataclass(frozen=True)
class AnalysisResult:
    metric_name: str
    latest_date: date
    baseline_window_days: int
    current_total: float
    baseline_average: float
    delta_cost: float
    delta_percent: float
    anomaly_flag: bool
    anomaly_score: float
    confidence: str
    data_is_partial: bool
    spike_summary: str
    likely_cause: str
    top_breakdowns: dict[str, list[DriverBreakdown]]
    recommendations: list[Recommendation]
    email_subject: str
    email_body: str


def _normalize_text(value: object, default: str) -> str:
    text = str(value).strip() if value is not None else ""
    return text if text else default


def _parse_float(value: object, field_name: str, row_number: int) -> float:
    text = str(value).strip() if value is not None else ""
    if not text:
        return 0.0
    try:
        return float(text)
    except ValueError as exc:
        raise ValueError(
            f"Invalid numeric value for {field_name} on row {row_number}: {value!r}"
        ) from exc


def _parse_date(value: object, row_number: int) -> date:
    text = str(value).strip() if value is not None else ""
    if not text:
        raise ValueError(f"Missing date on row {row_number}")
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(
            f"Invalid date for date on row {row_number}: {value!r}"
        ) from exc


def _row_from_mapping(raw: dict[str, object], row_number: int) -> CostRow:
    return CostRow(
        date=_parse_date(raw.get("date"), row_number),
        linked_account_id=_normalize_text(raw.get("linked_account_id"), "unknown"),
        linked_account_name=_normalize_text(raw.get("linked_account_name"), "Unknown account"),
        service=_normalize_text(raw.get("service"), "Unknown service"),
        region=_normalize_text(raw.get("region"), "Unknown region"),
        usage_type=_normalize_text(raw.get("usage_type"), "Unknown usage type"),
        operation=_normalize_text(raw.get("operation"), "Unknown operation"),
        tag_env=_normalize_text(raw.get("tag_env"), "unknown"),
        tag_owner=_normalize_text(raw.get("tag_owner"), "unknown"),
        unblended_cost=_parse_float(raw.get("unblended_cost"), "unblended_cost", row_number),
        amortized_cost=_parse_float(
            raw.get("amortized_cost") or raw.get("unblended_cost"),
            "amortized_cost",
            row_number,
        ),
        usage_amount=_parse_float(raw.get("usage_amount"), "usage_amount", row_number),
        usage_unit=_normalize_text(raw.get("usage_unit"), "N/A"),
    )


def load_cost_rows(source: str | Path | TextIO) -> list[CostRow]:
    if isinstance(source, (str, Path)):
        with Path(source).open(newline="", encoding="utf-8") as handle:
            return load_cost_rows(handle)

    reader = csv.DictReader(source)
    if not reader.fieldnames:
        raise ValueError("CSV is empty.")

    missing = sorted(REQUIRED_COLUMNS - set(reader.fieldnames))
    if missing:
        raise ValueError(f"Missing required column: {missing[0]}")

    rows: list[CostRow] = []
    for row_number, raw in enumerate(reader, start=2):
        rows.append(_row_from_mapping(raw, row_number))
    if not rows:
        raise ValueError("CSV contains no data rows.")
    return rows


def format_currency(value: float) -> str:
    return f"${value:,.2f}"


def format_percent(value: float) -> str:
    return f"{value:+.1f}%"


def format_date(value: date) -> str:
    return value.strftime("%b %d, %Y")


def is_partial_analysis(analysis: object) -> bool:
    partial_flag = getattr(analysis, "data_is_partial", None)
    if partial_flag is not None:
        return bool(partial_flag)

    latest_date = getattr(analysis, "latest_date", None)
    if isinstance(latest_date, date):
        return latest_date == date.today()

    return False


def markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    if not rows:
        return "_No rows to show._"
    header = "| " + " | ".join(headers) + " |"
    separator = "| " + " | ".join("---" for _ in headers) + " |"
    body = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([header, separator, *body])


def _unique_sorted_dates(rows: Iterable[CostRow]) -> list[date]:
    return sorted({row.date for row in rows})


def _date_range(start: date, end: date) -> list[date]:
    if end < start:
        return []
    current = start
    days: list[date] = []
    while current <= end:
        days.append(current)
        current = date.fromordinal(current.toordinal() + 1)
    return days


def _daily_totals(rows: Iterable[CostRow], metric_name: str) -> dict[date, float]:
    totals: dict[date, float] = {}
    for row in rows:
        value = getattr(row, metric_name)
        totals[row.date] = totals.get(row.date, 0.0) + value
    return totals


def _baseline_dates(dates: list[date], lookback_days: int) -> list[date]:
    if len(dates) < 2:
        raise ValueError("Need at least two distinct dates to score a spike.")
    window = min(lookback_days, len(dates) - 1)
    return dates[-(window + 1) : -1]


def _format_value(value: float, metric_name: str) -> str:
    if metric_name.endswith("_cost"):
        return format_currency(value)
    return f"{value:,.2f}"


def _dimension_value(row: CostRow, dimension: str) -> str:
    value = getattr(row, dimension)
    return value if value else "Unknown"


def _breakdowns_for_dimension(
    rows: list[CostRow],
    dimension: str,
    lookback_days: int,
    metric_name: str,
) -> list[DriverBreakdown]:
    dates = _unique_sorted_dates(rows)
    current_date = dates[-1]
    baseline_dates = set(_baseline_dates(dates, lookback_days))
    baseline_days = max(1, len(baseline_dates))

    current_totals: dict[str, float] = {}
    baseline_totals: dict[str, float] = {}

    for row in rows:
        value = getattr(row, metric_name)
        key = _dimension_value(row, dimension)
        if row.date == current_date:
            current_totals[key] = current_totals.get(key, 0.0) + value
        elif row.date in baseline_dates:
            baseline_totals[key] = baseline_totals.get(key, 0.0) + value / baseline_days

    keys = set(current_totals) | set(baseline_totals)
    baseline_sum = sum(max(0.0, current_totals.get(key, 0.0) - baseline_totals.get(key, 0.0)) for key in keys)
    breakdowns: list[DriverBreakdown] = []
    for key in keys:
        current_cost = current_totals.get(key, 0.0)
        baseline_cost = baseline_totals.get(key, 0.0)
        delta_cost = current_cost - baseline_cost
        delta_percent = ((delta_cost / baseline_cost) * 100.0) if baseline_cost else (100.0 if current_cost > 0 else 0.0)
        share = 0.0
        if baseline_sum > 0:
            share = max(0.0, delta_cost) / baseline_sum
        breakdowns.append(
            DriverBreakdown(
                dimension=dimension,
                value=key,
                current_cost=current_cost,
                baseline_cost=baseline_cost,
                delta_cost=delta_cost,
                delta_percent=delta_percent,
                share_of_spike=share,
            )
        )

    return sorted(
        breakdowns,
        key=lambda item: (-item.delta_cost, item.value.lower()),
    )


def _top_positive_breakdown(breakdowns: list[DriverBreakdown]) -> DriverBreakdown | None:
    for item in breakdowns:
        if item.delta_cost > 0:
            return item
    return breakdowns[0] if breakdowns else None


def _most_expensive_current_row(rows: list[CostRow], current_date: date) -> CostRow | None:
    current_rows = [row for row in rows if row.date == current_date]
    if not current_rows:
        return None
    return max(current_rows, key=lambda row: row.unblended_cost)


def _usage_hint(row: CostRow | None) -> str:
    if row is None:
        return ""
    service = row.service.lower()
    usage_type = row.usage_type.lower()
    operation = row.operation.lower()
    if "ec2" in service or "boxusage" in usage_type or "runinstances" in operation:
        return "more EC2 compute, likely scale-out or longer-running instances"
    if "rds" in service or usage_type.startswith("db.") or "database" in service:
        return "a busier or larger database instance"
    if "s3" in service or "storage" in usage_type:
        return "more storage or request volume"
    if "data transfer" in service or "natgateway" in usage_type or "transfer" in usage_type:
        return "higher network egress or cross-AZ traffic"
    if "lambda" in service:
        return "more function invocations or longer runtimes"
    return "higher usage in the service"


def _confidence_label(delta_percent: float, top_share: float) -> tuple[str, float]:
    anomaly_score = min(100.0, max(0.0, round(delta_percent, 1) + round(top_share * 50.0, 1)))
    if anomaly_score >= 70:
        return "High", anomaly_score
    if anomaly_score >= 45:
        return "Medium", anomaly_score
    return "Low", anomaly_score


def _calendar_daily_totals(rows: list[CostRow], metric_name: str) -> dict[date, float]:
    totals = _daily_totals(rows, metric_name)
    if not totals:
        return {}
    start = min(totals)
    end = max(totals)
    filled: dict[date, float] = {}
    for day in _date_range(start, end):
        filled[day] = totals.get(day, 0.0)
    return filled


def _analysis_dates(rows: list[CostRow]) -> list[date]:
    totals = _daily_totals(rows, "unblended_cost")
    if not totals:
        return []
    return _date_range(min(totals), max(totals))


def _compose_summary(
    current_total: float,
    baseline_average: float,
    delta_percent: float,
    latest_date: date,
    anomaly_flag: bool,
    top_service: DriverBreakdown | None,
    top_account: DriverBreakdown | None,
    data_is_partial: bool,
) -> str:
    driver_phrase = None
    if top_service and top_account:
        driver_phrase = f"{top_service.value} in {top_account.value}"
    elif top_service:
        driver_phrase = top_service.value
    elif top_account:
        driver_phrase = top_account.value

    if anomaly_flag:
        delta_text = f"{delta_percent:.1f}%"
        summary = (
            f"Spend is up {delta_text} vs the last 7 days, "
            f"rising from {format_currency(baseline_average)} per day to "
            f"{format_currency(current_total)} on {format_date(latest_date)}."
        )
        if driver_phrase:
            summary += f" The biggest lift is showing up in {driver_phrase}."
    elif delta_percent <= -5.0:
        summary = (
            f"Spend is down {abs(delta_percent):.1f}% vs the last 7 days, "
            f"easing from {format_currency(baseline_average)} per day to "
            f"{format_currency(current_total)} on {format_date(latest_date)}."
        )
        if driver_phrase:
            summary += f" {driver_phrase} remains the largest driver."
    else:
        summary = (
            f"Spend is roughly in line with the last 7 days, at "
            f"{format_currency(current_total)} on {format_date(latest_date)} vs a "
            f"{format_currency(baseline_average)} daily baseline."
        )
        if driver_phrase:
            summary += f" {driver_phrase} remains the largest driver."
        else:
            summary += " No clear anomaly detected."

    if data_is_partial:
        summary += " The latest day may still be incomplete."
    return summary


def _build_recommendations(
    service_breakdowns: list[DriverBreakdown],
    account_breakdowns: list[DriverBreakdown],
    region_breakdowns: list[DriverBreakdown],
    baseline_average: float,
    current_total: float,
) -> list[Recommendation]:
    top_service = _top_positive_breakdown(service_breakdowns)
    top_account = _top_positive_breakdown(account_breakdowns)
    top_region = _top_positive_breakdown(region_breakdowns)

    service_name = top_service.value if top_service else "the top service"
    account_name = top_account.value if top_account else "the top account"
    region_name = top_region.value if top_region else "the top region"

    service_delta = max(0.0, top_service.delta_cost if top_service else current_total - baseline_average)
    baseline_headroom = max(0.0, baseline_average)

    candidates: list[Recommendation] = [
        Recommendation(
            rank=0,
            title=f"Right-size {service_name} in {account_name}",
            rationale=(
                f"{service_name} accounts for the largest share of the spike. "
                f"Trim oversized instances, scale down idle capacity, or cap bursty jobs."
            ),
            estimated_savings=max(25.0, service_delta * 0.45),
            horizon="today",
            speed="today",
            confidence="high",
        ),
        Recommendation(
            rank=0,
            title=f"Check the deployment or autoscaling event in {account_name}",
            rationale=(
                f"The increase is concentrated in {account_name} and {region_name}. "
                f"Validate whether a deploy, batch job, or scaling rule created the extra spend."
            ),
            estimated_savings=max(10.0, service_delta * 0.20),
            horizon="today",
            speed="today",
            confidence="medium",
        ),
        Recommendation(
            rank=0,
            title=f"Review Savings Plan and RI coverage for steady baseline spend",
            rationale=(
                f"Even after the spike, {service_name} and {account_name} still define a stable baseline. "
                f"Improved commitment coverage can reduce recurring spend."
            ),
            estimated_savings=max(15.0, baseline_headroom * 0.08),
            horizon="this week",
            speed="this week",
            confidence="medium",
        ),
    ]

    speed_rank = {"today": 3, "this week": 2, "later": 1}
    confidence_rank = {"high": 3, "medium": 2, "low": 1}
    ordered = sorted(
        candidates,
        key=lambda item: (
            -item.estimated_savings,
            -speed_rank.get(item.speed, 0),
            -confidence_rank.get(item.confidence, 0),
            item.title.lower(),
        ),
    )
    return [
        Recommendation(
            rank=index + 1,
            title=item.title,
            rationale=item.rationale,
            estimated_savings=item.estimated_savings,
            horizon=item.horizon,
            speed=item.speed,
            confidence=item.confidence,
        )
        for index, item in enumerate(ordered[:3])
    ]


def _email_subject(latest_date: date, anomaly_flag: bool, top_service: DriverBreakdown | None, top_account: DriverBreakdown | None) -> str:
    if anomaly_flag and top_service and top_account:
        return (
            f"AWS spend up on {format_date(latest_date)}: "
            f"{top_service.value} in {top_account.value}"
        )
    return f"AWS spend summary for {format_date(latest_date)}"


def _email_body(
    spike_summary: str,
    likely_cause: str,
    recommendations: list[Recommendation],
) -> str:
    lines = [
        "Hi team,",
        "",
        spike_summary,
        likely_cause,
        "",
        "Recommended next steps:",
    ]
    for recommendation in recommendations:
        lines.append(
            f"{recommendation.rank}. {recommendation.title} "
            f"({format_currency(recommendation.estimated_savings)} est. savings, {recommendation.horizon})"
        )
        lines.append(f"   - {recommendation.rationale}")
    return "\n".join(lines)


def analyze_cost_rows(
    rows: list[CostRow],
    lookback_days: int = 7,
    metric_name: str = "unblended_cost",
) -> AnalysisResult:
    dates = _analysis_dates(rows)
    if len(dates) < 2:
        raise ValueError("Need at least two distinct dates to score a spike.")
    current_date = dates[-1]
    baseline_dates = _baseline_dates(dates, lookback_days)
    baseline_days = len(baseline_dates)

    totals = _calendar_daily_totals(rows, metric_name)
    current_total = totals[current_date]
    baseline_average = sum(totals[day] for day in baseline_dates) / baseline_days
    delta_cost = current_total - baseline_average
    delta_percent = ((delta_cost / baseline_average) * 100.0) if baseline_average else (100.0 if current_total > 0 else 0.0)

    service_breakdowns = _breakdowns_for_dimension(rows, "service", lookback_days, metric_name)
    account_breakdowns = _breakdowns_for_dimension(rows, "linked_account_name", lookback_days, metric_name)
    region_breakdowns = _breakdowns_for_dimension(rows, "region", lookback_days, metric_name)
    tag_breakdowns = _breakdowns_for_dimension(rows, "tag_env", lookback_days, metric_name)

    top_service = _top_positive_breakdown(service_breakdowns)
    top_account = _top_positive_breakdown(account_breakdowns)
    top_region = _top_positive_breakdown(region_breakdowns)

    top_share = top_service.share_of_spike if top_service else 0.0
    confidence, anomaly_score = _confidence_label(delta_percent, top_share)
    anomaly_flag = delta_percent >= 20.0 and delta_cost > 0.0
    data_is_partial = current_date == date.today()

    summary = _compose_summary(
        current_total,
        baseline_average,
        delta_percent,
        current_date,
        anomaly_flag,
        top_service,
        top_account,
        data_is_partial,
    )
    likely_cause = (
        f"The increase is concentrated in {top_service.value if top_service else 'the top service'} "
        f"inside {top_account.value if top_account else 'the top account'} "
        f"and {top_region.value if top_region else 'the top region'}. "
        f"The usage pattern suggests {_usage_hint(_most_expensive_current_row(rows, current_date))}."
    )
    recommendations = _build_recommendations(
        service_breakdowns,
        account_breakdowns,
        region_breakdowns,
        baseline_average,
        current_total,
    )
    email_subject = _email_subject(current_date, anomaly_flag, top_service, top_account)
    return AnalysisResult(
        metric_name=metric_name,
        latest_date=current_date,
        baseline_window_days=baseline_days,
        current_total=current_total,
        baseline_average=baseline_average,
        delta_cost=delta_cost,
        delta_percent=delta_percent,
        anomaly_flag=anomaly_flag,
        anomaly_score=anomaly_score,
        confidence=confidence,
        data_is_partial=data_is_partial,
        spike_summary=summary,
        likely_cause=likely_cause,
        top_breakdowns={
            "service": service_breakdowns[:3],
            "account": account_breakdowns[:3],
            "region": region_breakdowns[:3],
            "tag_env": tag_breakdowns[:3],
        },
        recommendations=recommendations,
        email_subject=email_subject,
        email_body=_email_body(summary, likely_cause, recommendations),
    )


def build_chart_rows(rows: list[CostRow], lookback_days: int = 7, metric_name: str = "unblended_cost") -> list[dict[str, object]]:
    dates = _analysis_dates(rows)
    baseline_dates = _baseline_dates(dates, lookback_days)
    baseline_totals = _daily_totals([row for row in rows if row.date in baseline_dates], metric_name)
    current_totals = _calendar_daily_totals(rows, metric_name)
    baseline_average = sum(baseline_totals.values()) / len(baseline_dates) if baseline_dates else 0.0

    chart_rows: list[dict[str, object]] = []
    for day in dates:
        chart_rows.append(
            {
                "date": day.isoformat(),
                "series": "Actual",
                "cost": current_totals.get(day, 0.0),
            }
        )
        chart_rows.append(
            {
                "date": day.isoformat(),
                "series": "7-day baseline avg",
                "cost": baseline_average,
            }
        )
    return chart_rows
