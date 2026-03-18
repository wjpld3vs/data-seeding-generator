from __future__ import annotations

from datetime import date, timedelta

from config import GenerationConfig
from generators.employees import hire_date_for_index
from utils.distributions import allocation_for_slot, bounded_step_days


FUTURE_DATE = date(9999, 1, 1)
TITLE_TRACKS = [
    ["Assistant Engineer", "Engineer", "Senior Engineer", "Staff"],
    ["Technique Leader", "Senior Staff", "Engineering Manager", "Senior Manager"],
    ["Data Analyst", "Senior Data Analyst", "Analytics Lead", "Director Analytics"],
    ["Sales Representative", "Senior Sales Representative", "Sales Manager", "Regional Director"],
]


def generate_titles(config: GenerationConfig):
    total_rows = config.table_counts["titles"]
    for emp_index in range(config.employee_count):
        history_rows = allocation_for_slot(emp_index, total_rows, config.employee_count)
        if history_rows == 0:
            continue

        hire_date = hire_date_for_index(emp_index, config)
        title_track = TITLE_TRACKS[emp_index % len(TITLE_TRACKS)]
        cursor = hire_date
        for history_index in range(history_rows):
            next_cursor = _title_boundary(config, emp_index, history_index, cursor, history_rows)
            title = title_track[min(history_index, len(title_track) - 1)]
            yield {
                "emp_no": config.start_emp_no + emp_index,
                "title": title,
                "from_date": cursor.isoformat(),
                "to_date": (FUTURE_DATE if history_index == history_rows - 1 else next_cursor).isoformat(),
            }
            cursor = next_cursor


def _title_boundary(
    config: GenerationConfig,
    emp_index: int,
    history_index: int,
    cursor: date,
    history_rows: int,
) -> date:
    if history_index >= history_rows - 1:
        return FUTURE_DATE
    span = bounded_step_days(
        config.seed,
        emp_index,
        history_index,
        minimum_days=365 * 2,
        maximum_days=365 * 6,
    )
    boundary = cursor + timedelta(days=span)
    if boundary > date(2099, 1, 1):
        boundary = date(2099, 1, 1)
    if boundary <= cursor:
        boundary = cursor + timedelta(days=180)
    return boundary
