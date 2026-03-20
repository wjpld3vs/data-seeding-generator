from __future__ import annotations

import json
from datetime import date

from config import AppSettings, GenerationConfig


TABLES = ["employees", "departments", "dept_emp", "dept_manager", "salaries", "titles"]
DEPENDENCIES = {
    "dept_emp": ["employees", "departments"],
    "dept_manager": ["employees", "departments", "dept_emp"],
    "salaries": ["employees"],
    "titles": ["employees"],
}


class ValidationError(ValueError):
    pass


def build_generation_config(form_data, settings: AppSettings) -> GenerationConfig:
    selected_tables = [table for table in TABLES if form_data.get(f"enable_{table}") == "on"]
    if not selected_tables:
        raise ValidationError("Selecciona al menos una tabla para generar.")

    table_counts = {table: _positive_int(form_data.get(f"count_{table}", "0"), table) for table in TABLES}
    for table in selected_tables:
        if table_counts[table] <= 0:
            raise ValidationError(f"La tabla {table} debe tener al menos 1 registro.")
        if table_counts[table] > settings.max_records:
            raise ValidationError(
                f"La tabla {table} supera el límite configurado ({settings.max_records:,} registros)."
            )

    birth_date_start = _parse_date(form_data.get("birth_date_start"), "birth_date_start")
    birth_date_end = _parse_date(form_data.get("birth_date_end"), "birth_date_end")
    hire_date_start = _parse_date(form_data.get("hire_date_start"), "hire_date_start")
    hire_date_end = _parse_date(form_data.get("hire_date_end"), "hire_date_end")

    if birth_date_start > birth_date_end:
        raise ValidationError("El rango de birth_date es inválido.")
    if hire_date_start > hire_date_end:
        raise ValidationError("El rango de hire_date es inválido.")

    distribution = form_data.get("distribution", "uniform")
    if distribution not in {"uniform", "normal", "custom"}:
        raise ValidationError("Distribución inválida.")

    custom_distribution = []
    if distribution == "custom":
        raw_distribution = (form_data.get("custom_distribution") or "").strip()
        if raw_distribution:
            try:
                custom_distribution = [float(value) for value in json.loads(raw_distribution)]
            except (TypeError, ValueError, json.JSONDecodeError) as exc:
                raise ValidationError("La distribución personalizada debe ser un JSON de números.") from exc
            if not custom_distribution or sum(custom_distribution) <= 0:
                raise ValidationError("La distribución personalizada debe incluir pesos positivos.")

    for table_name, required_tables in DEPENDENCIES.items():
        if table_name not in selected_tables:
            continue
        for required_table in required_tables:
            if required_table not in selected_tables:
                raise ValidationError(
                    f"La tabla {table_name} requiere que también generes {required_table}."
                )

    if "dept_manager" in selected_tables and table_counts["dept_emp"] < table_counts["departments"]:
        raise ValidationError(
            "Para generar dept_manager con consistencia básica, dept_emp debe tener al menos un registro por departamento."
        )
    if "departments" in selected_tables and table_counts["departments"] > 999:
        raise ValidationError("departments no puede superar 999 registros para conservar el formato d001-d999.")

    batch_size = _positive_int(form_data.get("batch_size", str(settings.batch_size)), "batch_size")
    if batch_size == 0:
        raise ValidationError("batch_size debe ser mayor a cero.")

    mode = form_data.get("mode", "streaming")
    if mode not in {"streaming", "bulk_insert"}:
        raise ValidationError("Modo inválido.")

    export_format = form_data.get("export_format", "sql")
    if export_format not in {"sql", "csv", "json"}:
        raise ValidationError("Formato de exportación inválido.")

    target = form_data.get("target", "file")
    if target not in {"file", "database"}:
        raise ValidationError("Destino inválido.")

    seed = int(form_data.get("seed", "42"))

    dirty_data_percent = _parse_percent(form_data.get("dirty_data_percent", "0"), "dirty_data_percent")
    dirty_data_tables = {}
    for table in selected_tables:
        raw = form_data.get(f"dirty_data_{table}", "").strip()
        if raw:
            dirty_data_tables[table] = _parse_percent(raw, f"dirty_data_{table}")

    return GenerationConfig(
        selected_tables=selected_tables,
        table_counts=table_counts,
        birth_date_start=birth_date_start,
        birth_date_end=birth_date_end,
        hire_date_start=hire_date_start,
        hire_date_end=hire_date_end,
        distribution=distribution,
        custom_distribution=custom_distribution,
        use_realistic_names=form_data.get("use_realistic_names") == "on",
        coherent_salaries=form_data.get("coherent_salaries") == "on",
        valid_relationships=form_data.get("valid_relationships") == "on",
        seed=seed,
        batch_size=batch_size,
        mode=mode,
        export_format=export_format,
        target=target,
        start_emp_no=int(form_data.get("start_emp_no", settings.start_emp_no)),
        dirty_data_percent=dirty_data_percent,
        dirty_data_tables=dirty_data_tables,
    )


def validate_generation_relationships(config: GenerationConfig, departments: list[dict[str, str]]):
    if "departments" in config.selected_tables and len(departments) != config.department_count:
        raise ValidationError("No se pudieron preparar los departamentos esperados.")
    if "employees" in config.selected_tables and config.employee_count <= 0:
        raise ValidationError("employees debe ser mayor a cero.")
    if "dept_emp" in config.selected_tables and not departments:
        raise ValidationError("dept_emp requiere departamentos válidos.")
    if "dept_manager" in config.selected_tables and config.table_counts["dept_manager"] > config.table_counts["dept_emp"]:
        raise ValidationError("dept_manager no puede superar dept_emp si se busca coherencia relacional básica.")


def _parse_date(value: str | None, field_name: str) -> date:
    if not value:
        raise ValidationError(f"Falta el campo {field_name}.")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError(f"Fecha inválida en {field_name}.") from exc


def _parse_percent(value: str, field_name: str) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"El campo {field_name} debe ser numérico.") from exc
    if parsed < 0 or parsed > 100:
        raise ValidationError(f"El campo {field_name} debe estar entre 0 y 100.")
    return parsed


def _positive_int(value: str, field_name: str) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"El campo {field_name} debe ser numérico.") from exc
    if parsed < 0:
        raise ValidationError(f"El campo {field_name} no puede ser negativo.")
    return parsed
