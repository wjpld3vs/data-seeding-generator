from __future__ import annotations

from datetime import date, timedelta

from config import GenerationConfig
from utils.distributions import stable_unit
from utils.faker_provider import NameProvider


def generate_employees(config: GenerationConfig, name_provider: NameProvider):
    for index in range(config.employee_count):
        yield build_employee_row(index, config, name_provider)


def build_employee_row(index: int, config: GenerationConfig, name_provider: NameProvider):
    gender = "M" if stable_unit(config.seed, index, 1) < 0.55 else "F"
    first_name, last_name = name_provider.person(index, gender, config.use_realistic_names)
    birth_date = birth_date_for_index(index, config)
    hire_date = hire_date_for_index(index, config, birth_date)
    return {
        "emp_no": config.start_emp_no + index,
        "birth_date": birth_date.isoformat(),
        "first_name": first_name,
        "last_name": last_name,
        "gender": gender,
        "hire_date": hire_date.isoformat(),
    }


def birth_date_for_index(index: int, config: GenerationConfig) -> date:
    return _sample_date(config.birth_date_start, config.birth_date_end, config.seed, index, 7)


def hire_date_for_index(index: int, config: GenerationConfig, birth_date: date | None = None) -> date:
    birth_date = birth_date or birth_date_for_index(index, config)
    legal_hire_start = _add_years(birth_date, 18)
    hire_start = max(legal_hire_start, config.hire_date_start)
    hire_end = config.hire_date_end
    if hire_start > hire_end:
        hire_start = hire_end
    return _sample_date(hire_start, hire_end, config.seed, index, 19)


def _sample_date(start: date, end: date, seed: int, index: int, salt: int) -> date:
    days = max((end - start).days, 0)
    offset = int(stable_unit(seed, index, salt) * (days + 1))
    return start + timedelta(days=offset)


def _add_years(value: date, years: int) -> date:
    try:
        return value.replace(year=value.year + years)
    except ValueError:
        return value.replace(month=2, day=28, year=value.year + years)
