from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional dependency
    load_dotenv = None


BASE_DIR = Path(__file__).resolve().parent

if load_dotenv is not None:
    load_dotenv(BASE_DIR / ".env")


@dataclass(slots=True)
class AppSettings:
    db_host: str = os.getenv("DB_HOST", "localhost")
    db_port: int = int(os.getenv("DB_PORT", "3306"))
    db_user: str = os.getenv("DB_USER", "root")
    db_password: str = os.getenv("DB_PASSWORD", "secret")
    db_name: str = os.getenv("DB_NAME", "employees")
    batch_size: int = int(os.getenv("BATCH_SIZE", "10000"))
    max_records: int = int(os.getenv("MAX_RECORDS", "10000000"))
    start_emp_no: int = int(os.getenv("START_EMP_NO", "5000001"))
    output_dir: Path = Path(os.getenv("OUTPUT_DIR", BASE_DIR / "generated"))
    secret_key: str = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")
    host: str = os.getenv("FLASK_HOST", "127.0.0.1")
    port: int = int(os.getenv("FLASK_PORT", "5000"))
    debug: bool = os.getenv("FLASK_DEBUG", "0") == "1"
    use_reloader: bool = os.getenv("FLASK_USE_RELOADER", "0") == "1"


SETTINGS = AppSettings()


@dataclass(slots=True)
class GenerationConfig:
    selected_tables: list[str]
    table_counts: dict[str, int]
    birth_date_start: date
    birth_date_end: date
    hire_date_start: date
    hire_date_end: date
    distribution: str
    custom_distribution: list[float] = field(default_factory=list)
    use_realistic_names: bool = True
    coherent_salaries: bool = True
    valid_relationships: bool = True
    seed: int = 42
    batch_size: int = SETTINGS.batch_size
    mode: str = "streaming"
    export_format: str = "sql"
    target: str = "file"
    start_emp_no: int = SETTINGS.start_emp_no
    dirty_data_percent: float = 0.0
    dirty_data_tables: dict[str, float] = field(default_factory=dict)

    @property
    def employee_count(self) -> int:
        return self.table_counts.get("employees", 0)

    @property
    def department_count(self) -> int:
        return self.table_counts.get("departments", 0)
