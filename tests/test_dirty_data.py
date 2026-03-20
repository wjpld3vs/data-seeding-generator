from __future__ import annotations

from datetime import date

from config import GenerationConfig
from generators.departments import generate_departments
from generators.employees import generate_employees
from utils.dirty import DirtyDataInjector
from utils.faker_provider import NameProvider


def build_config(**overrides) -> GenerationConfig:
    defaults = dict(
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
    defaults.update(overrides)
    return GenerationConfig(**defaults)


def test_zero_percent_produces_no_dirty_rows():
    injector = DirtyDataInjector(seed=42, dirty_percent=0.0)
    config = build_config()
    provider = NameProvider(config.seed)
    rows = list(generate_employees(config, provider))

    for index, row in enumerate(rows):
        result = injector.dirty_row("employees", row, index)
        assert result == row


def test_hundred_percent_dirties_all_rows():
    injector = DirtyDataInjector(seed=42, dirty_percent=100.0)
    config = build_config()
    provider = NameProvider(config.seed)
    rows = list(generate_employees(config, provider))

    dirty_count = 0
    for index, row in enumerate(rows):
        result = injector.dirty_row("employees", row, index)
        if result != row:
            dirty_count += 1
    assert dirty_count == len(rows)


def test_per_table_override_takes_precedence():
    injector = DirtyDataInjector(
        seed=42,
        dirty_percent=0.0,
        dirty_tables={"employees": 100.0},
    )
    config = build_config()
    provider = NameProvider(config.seed)
    rows = list(generate_employees(config, provider))

    dirty_count = 0
    for index, row in enumerate(rows):
        result = injector.dirty_row("employees", row, index)
        if result != row:
            dirty_count += 1
    assert dirty_count == len(rows)

    departments = list(generate_departments(config.table_counts["departments"]))
    for index, row in enumerate(departments):
        result = injector.dirty_row("departments", row, index)
        assert result == row


def test_dirty_row_produces_null_or_bad_format():
    injector = DirtyDataInjector(seed=42, dirty_percent=100.0)
    config = build_config()
    provider = NameProvider(config.seed)
    rows = list(generate_employees(config, provider))

    has_null = False
    has_bad_format = False
    for index, row in enumerate(rows):
        result = injector.dirty_row("employees", row, index)
        for key, value in result.items():
            original = row[key]
            if value is None and original is not None:
                has_null = True
            elif value != original and value is not None:
                has_bad_format = True

    assert has_null, "Expected at least one NULL corruption"
    assert has_bad_format, "Expected at least one bad-format corruption"


def test_deterministic_with_same_seed():
    injector_a = DirtyDataInjector(seed=99, dirty_percent=50.0)
    injector_b = DirtyDataInjector(seed=99, dirty_percent=50.0)
    config = build_config(seed=99)
    provider = NameProvider(config.seed)
    rows = list(generate_employees(config, provider))

    for index, row in enumerate(rows):
        assert injector_a.dirty_row("employees", row, index) == injector_b.dirty_row("employees", row, index)
