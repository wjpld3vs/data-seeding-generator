from __future__ import annotations

from datetime import date, timedelta

from config import GenerationConfig
from generators.employees import hire_date_for_index
from utils.distributions import allocation_for_slot, bounded_step_days, salary_for_distribution


FUTURE_DATE = date(9999, 1, 1)


def generate_salaries(config: GenerationConfig):
    total_rows = config.table_counts["salaries"]
    for emp_index in range(config.employee_count):
        history_rows = allocation_for_slot(emp_index, total_rows, config.employee_count)
        if history_rows == 0:
            continue

        hire_date = hire_date_for_index(emp_index, config)
        salary = salary_for_distribution(
            config.seed,
            emp_index,
            0,
            config.distribution,
            config.custom_distribution,
        )
        cursor = hire_date
        for history_index in range(history_rows):
            next_cursor = _salary_boundary(config, emp_index, history_index, cursor, history_rows)
            yield {
                "emp_no": config.start_emp_no + emp_index,
                "salary": salary,
                "from_date": cursor.isoformat(),
                "to_date": (FUTURE_DATE if history_index == history_rows - 1 else next_cursor).isoformat(),
            }
            cursor = next_cursor
            salary = min(
                250000,
                salary + 900 + int(salary * (0.025 + ((emp_index + history_index) % 7) * 0.01)),
            )


def _salary_boundary(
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
        minimum_days=365,
        maximum_days=365 * 4,
    )
    boundary = cursor + timedelta(days=span)
    if boundary > date(2099, 1, 1):
        boundary = date(2099, 1, 1)
    if boundary <= cursor:
        boundary = cursor + timedelta(days=120)
    return boundary
