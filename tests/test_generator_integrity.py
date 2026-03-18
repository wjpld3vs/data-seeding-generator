from __future__ import annotations

from datetime import date

from config import GenerationConfig
from generators.departments import generate_departments
from generators.employees import generate_employees
from generators.relations import generate_dept_emp
from generators.salaries import generate_salaries
from services.validator import validate_generation_relationships
from utils.faker_provider import NameProvider


def build_config() -> GenerationConfig:
    return GenerationConfig(
        selected_tables=["departments", "employees", "dept_emp", "salaries", "titles"],
        table_counts={
            "departments": 4,
            "employees": 20,
            "dept_emp": 30,
            "dept_manager": 4,
            "salaries": 50,
            "titles": 30,
        },
        birth_date_start=date(1965, 1, 1),
        birth_date_end=date(1995, 12, 31),
        hire_date_start=date(1990, 1, 1),
        hire_date_end=date(2020, 12, 31),
        distribution="uniform",
        seed=101,
        batch_size=100,
    )


def test_employee_generator_produces_unique_keys_and_valid_dates():
    config = build_config()
    provider = NameProvider(config.seed)
    rows = list(generate_employees(config, provider))

    assert len(rows) == config.table_counts["employees"]
    assert len({row["emp_no"] for row in rows}) == len(rows)
    for row in rows:
        birth_date = date.fromisoformat(row["birth_date"])
        hire_date = date.fromisoformat(row["hire_date"])
        legal_age = birth_date.replace(year=birth_date.year + 18, day=min(birth_date.day, 28))
        assert hire_date >= legal_age


def test_relationship_generators_reference_existing_keys():
    config = build_config()
    departments = list(generate_departments(config.table_counts["departments"]))
    validate_generation_relationships(config, departments)

    employee_ids = {config.start_emp_no + index for index in range(config.table_counts["employees"])}
    department_ids = {department["dept_no"] for department in departments}

    dept_emp_rows = list(generate_dept_emp(config, departments))
    salary_rows = list(generate_salaries(config))

    assert len(dept_emp_rows) == config.table_counts["dept_emp"]
    assert len(salary_rows) == config.table_counts["salaries"]

    for row in dept_emp_rows:
        assert row["emp_no"] in employee_ids
        assert row["dept_no"] in department_ids
        assert date.fromisoformat(row["from_date"]) < date.fromisoformat(row["to_date"])

    for row in salary_rows:
        assert row["emp_no"] in employee_ids
        assert row["salary"] >= 32000
