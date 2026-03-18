from __future__ import annotations

import math
from datetime import date, timedelta

from config import GenerationConfig
from generators.employees import hire_date_for_index
from utils.distributions import allocation_for_slot, bounded_step_days


FUTURE_DATE = date(9999, 1, 1)


def generate_dept_emp(config: GenerationConfig, departments: list[dict[str, str]]):
    total_rows = config.table_counts["dept_emp"]
    department_count = len(departments)
    for emp_index in range(config.employee_count):
        history_rows = allocation_for_slot(emp_index, total_rows, config.employee_count)
        if history_rows == 0:
            continue
        hire_date = hire_date_for_index(emp_index, config)
        dept_index = emp_index % department_count
        cursor = hire_date
        for history_index in range(history_rows):
            next_cursor = _next_boundary(config, emp_index, history_index, cursor, history_rows, 365 * 2, 365 * 6)
            yield {
                "emp_no": config.start_emp_no + emp_index,
                "dept_no": departments[(dept_index + history_index) % department_count]["dept_no"],
                "from_date": cursor.isoformat(),
                "to_date": (FUTURE_DATE if history_index == history_rows - 1 else next_cursor).isoformat(),
            }
            cursor = next_cursor


def generate_dept_manager(config: GenerationConfig, departments: list[dict[str, str]]):
    total_rows = config.table_counts["dept_manager"]
    department_count = len(departments)
    dept_emp_rows = config.table_counts.get("dept_emp", 0)
    assigned_limit = config.employee_count if dept_emp_rows >= config.employee_count else dept_emp_rows
    assigned_limit = max(assigned_limit, department_count)

    for dept_index in range(department_count):
        manager_rows = allocation_for_slot(dept_index, total_rows, department_count)
        if manager_rows == 0:
            continue

        cursor = max(config.hire_date_start, date(1990, 1, 1))
        for history_index in range(manager_rows):
            candidate_count = max(1, math.ceil(max(assigned_limit - dept_index, 1) / department_count))
            employee_offset = history_index % candidate_count
            employee_index = dept_index + employee_offset * department_count
            if employee_index >= config.employee_count:
                employee_index = dept_index % config.employee_count

            hire_date = hire_date_for_index(employee_index, config)
            from_date = max(cursor, hire_date + timedelta(days=180))
            next_cursor = _next_boundary(config, employee_index, history_index, from_date, manager_rows, 365 * 3, 365 * 7)
            yield {
                "emp_no": config.start_emp_no + employee_index,
                "dept_no": departments[dept_index]["dept_no"],
                "from_date": from_date.isoformat(),
                "to_date": (FUTURE_DATE if history_index == manager_rows - 1 else next_cursor).isoformat(),
            }
            cursor = next_cursor


def _next_boundary(
    config: GenerationConfig,
    entity_index: int,
    history_index: int,
    cursor: date,
    history_rows: int,
    minimum_days: int,
    maximum_days: int,
) -> date:
    if history_index >= history_rows - 1:
        return FUTURE_DATE
    span = bounded_step_days(
        config.seed,
        entity_index,
        history_index,
        minimum_days=minimum_days,
        maximum_days=maximum_days,
    )
    boundary = cursor + timedelta(days=span)
    max_boundary = date(2099, 1, 1)
    if boundary > max_boundary:
        remaining = history_rows - history_index - 1
        boundary = min(max_boundary - timedelta(days=remaining * 30), max_boundary)
    if boundary <= cursor:
        boundary = cursor + timedelta(days=30)
    return boundary
