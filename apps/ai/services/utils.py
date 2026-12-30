from datetime import date, timedelta
from decimal import Decimal
from typing import Any


def month_bounds(today: date) -> tuple[date, date, date, date]:
    current_start = today.replace(day=1)
    if current_start.month == 12:
        next_start = current_start.replace(year=current_start.year + 1, month=1)
    else:
        next_start = current_start.replace(month=current_start.month + 1)
    current_end = next_start - timedelta(days=1)
    prev_end = current_start - timedelta(days=1)
    return current_start, current_end, prev_end.replace(day=1), prev_end


def calc_pct(part: int | Decimal, total: int | Decimal) -> float:
    return round(float(part) / float(total) * 100, 1) if total else 0.0


def format_top_points(qs_rows: Any) -> list[dict[str, Any]]:
    return [
        {
            "rank": idx,
            "student": str(row["student__full_name"]),
            "points": int(row["total_points"] or 0),
        }
        for idx, row in enumerate(qs_rows, start=1)
    ]
