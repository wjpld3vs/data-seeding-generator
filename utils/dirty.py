from __future__ import annotations

import random
from dataclasses import dataclass, field


DIRTY_STRATEGIES = {
    "employees": {
        "nullable_fields": ["first_name", "last_name", "birth_date", "hire_date", "gender"],
        "bad_format": {
            "birth_date": ["not-a-date", "31/02/1990", "2099-13-45", "00-00-0000", ""],
            "hire_date": ["not-a-date", "99/99/9999", "yesterday", "0000-00-00", ""],
            "gender": ["X", "Z", "MALE", "123", ""],
            "first_name": ["", "12345", "@#$%^&", None],
            "last_name": ["", "12345", "@#$%^&", None],
            "emp_no": [-1, 0, 99999999999, "ABC"],
        },
    },
    "departments": {
        "nullable_fields": ["dept_name"],
        "bad_format": {
            "dept_no": ["", "ABC", "d0000", "d-1", "999", None],
            "dept_name": ["", "12345", None],
        },
    },
    "dept_emp": {
        "nullable_fields": ["from_date", "to_date"],
        "bad_format": {
            "emp_no": [-1, 0, 99999999999, "ABC"],
            "dept_no": ["", "ABC", "d0000", None],
            "from_date": ["not-a-date", "9999-99-99", "", None],
            "to_date": ["not-a-date", "0000-00-00", "", None],
        },
    },
    "dept_manager": {
        "nullable_fields": ["from_date", "to_date"],
        "bad_format": {
            "emp_no": [-1, 0, 99999999999, "ABC"],
            "dept_no": ["", "ABC", "d0000", None],
            "from_date": ["not-a-date", "9999-99-99", "", None],
            "to_date": ["not-a-date", "0000-00-00", "", None],
        },
    },
    "salaries": {
        "nullable_fields": ["salary", "from_date", "to_date"],
        "bad_format": {
            "emp_no": [-1, 0, 99999999999, "ABC"],
            "salary": [-50000, 0, 999999999, "mucho", "", None],
            "from_date": ["not-a-date", "", None],
            "to_date": ["not-a-date", "", None],
        },
    },
    "titles": {
        "nullable_fields": ["title", "from_date", "to_date"],
        "bad_format": {
            "emp_no": [-1, 0, 99999999999, "ABC"],
            "title": ["", "12345", None],
            "from_date": ["not-a-date", "", None],
            "to_date": ["not-a-date", "", None],
        },
    },
}

CORRUPTION_NULL = "null"
CORRUPTION_FORMAT = "format"
CORRUPTION_TYPES = [CORRUPTION_NULL, CORRUPTION_FORMAT]


@dataclass(slots=True)
class DirtyDataInjector:
    seed: int
    dirty_percent: float = 0.0
    dirty_tables: dict[str, float] = field(default_factory=dict)

    def effective_percent(self, table_name: str) -> float:
        return self.dirty_tables.get(table_name, self.dirty_percent)

    def should_dirty(self, table_name: str, row_index: int) -> bool:
        pct = self.effective_percent(table_name)
        if pct <= 0:
            return False
        rng = random.Random(self.seed ^ (row_index * 7919) ^ hash(table_name))
        return rng.random() * 100 < pct

    def dirty_row(self, table_name: str, row: dict, row_index: int) -> dict:
        if not self.should_dirty(table_name, row_index):
            return row

        strategies = DIRTY_STRATEGIES.get(table_name)
        if not strategies:
            return row

        rng = random.Random(self.seed ^ (row_index * 6571) ^ hash(table_name))
        corruption_type = rng.choice(CORRUPTION_TYPES)
        dirty = dict(row)

        if corruption_type == CORRUPTION_NULL:
            nullable = strategies["nullable_fields"]
            target_field = rng.choice(nullable)
            dirty[target_field] = None
        else:
            bad_format = strategies["bad_format"]
            target_field = rng.choice(list(bad_format.keys()))
            dirty[target_field] = rng.choice(bad_format[target_field])

        return dirty
