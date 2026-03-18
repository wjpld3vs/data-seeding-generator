from __future__ import annotations

from itertools import cycle, islice


DEPARTMENT_NAMES = [
    "Customer Service",
    "Development",
    "Finance",
    "Human Resources",
    "Marketing",
    "Production",
    "Quality Management",
    "Research",
    "Sales",
    "Business Intelligence",
    "Data Platform",
    "Security",
    "Procurement",
    "Logistics",
    "Operations",
    "Corporate Strategy",
]


def generate_departments(count: int):
    for index, name in enumerate(islice(cycle(DEPARTMENT_NAMES), count), start=1):
        dept_no = f"d{index:03d}"
        yield {
            "dept_no": dept_no,
            "dept_name": _department_name(name, index),
        }


def _department_name(base_name: str, index: int) -> str:
    if index <= len(DEPARTMENT_NAMES):
        return base_name
    suffix = index - len(DEPARTMENT_NAMES)
    return f"{base_name} {suffix}"
