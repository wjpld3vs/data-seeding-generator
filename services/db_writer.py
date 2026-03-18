from __future__ import annotations

import csv
import json
from datetime import date, datetime
from pathlib import Path

from config import AppSettings, GenerationConfig

try:
    import pymysql
except ImportError:  # pragma: no cover - optional dependency
    pymysql = None


TABLE_COLUMNS = {
    "employees": ["emp_no", "birth_date", "first_name", "last_name", "gender", "hire_date"],
    "departments": ["dept_no", "dept_name"],
    "dept_emp": ["emp_no", "dept_no", "from_date", "to_date"],
    "dept_manager": ["emp_no", "dept_no", "from_date", "to_date"],
    "salaries": ["emp_no", "salary", "from_date", "to_date"],
    "titles": ["emp_no", "title", "from_date", "to_date"],
}


class BaseWriter:
    def __init__(self, table_name: str, output_path: Path | None = None):
        self.table_name = table_name
        self.output_path = output_path

    def write_rows(self, rows: list[dict]):
        raise NotImplementedError

    def close(self):
        return None


class SqlFileWriter(BaseWriter):
    def __init__(self, table_name: str, output_path: Path):
        super().__init__(table_name, output_path)
        self.columns = TABLE_COLUMNS[table_name]
        self._handle = output_path.open("w", encoding="utf-8", newline="")
        self._handle.write("SET FOREIGN_KEY_CHECKS=0;\n")

    def write_rows(self, rows: list[dict]):
        if not rows:
            return
        tuples = ",\n".join(
            "(" + ", ".join(_sql_value(row[column]) for column in self.columns) + ")"
            for row in rows
        )
        self._handle.write(
            f"INSERT INTO {self.table_name} ({', '.join(self.columns)}) VALUES\n{tuples};\n"
        )

    def close(self):
        self._handle.write("SET FOREIGN_KEY_CHECKS=1;\n")
        self._handle.close()


class CsvFileWriter(BaseWriter):
    def __init__(self, table_name: str, output_path: Path):
        super().__init__(table_name, output_path)
        self.columns = TABLE_COLUMNS[table_name]
        self._handle = output_path.open("w", encoding="utf-8", newline="")
        self._writer = csv.DictWriter(self._handle, fieldnames=self.columns)
        self._writer.writeheader()

    def write_rows(self, rows: list[dict]):
        if rows:
            self._writer.writerows(rows)

    def close(self):
        self._handle.close()


class JsonLinesWriter(BaseWriter):
    def __init__(self, table_name: str, output_path: Path):
        super().__init__(table_name, output_path)
        self._handle = output_path.open("w", encoding="utf-8", newline="")

    def write_rows(self, rows: list[dict]):
        for row in rows:
            self._handle.write(json.dumps(row, ensure_ascii=True) + "\n")

    def close(self):
        self._handle.close()


class MySqlWriter(BaseWriter):
    def __init__(self, table_name: str, settings: AppSettings):
        if pymysql is None:
            raise RuntimeError("PyMySQL no está instalado. Instálalo para escritura directa en MySQL.")
        super().__init__(table_name)
        self.columns = TABLE_COLUMNS[table_name]
        self._connection = pymysql.connect(
            host=settings.db_host,
            port=settings.db_port,
            user=settings.db_user,
            password=settings.db_password,
            database=settings.db_name,
            autocommit=False,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.Cursor,
        )
        self._statement = (
            f"INSERT INTO {table_name} ({', '.join(self.columns)}) "
            f"VALUES ({', '.join(['%s'] * len(self.columns))})"
        )

    def write_rows(self, rows: list[dict]):
        if not rows:
            return
        payload = [tuple(row[column] for column in self.columns) for row in rows]
        with self._connection.cursor() as cursor:
            cursor.executemany(self._statement, payload)
        self._connection.commit()

    def close(self):
        self._connection.close()


class WriterFactory:
    def __init__(self, settings: AppSettings, config: GenerationConfig, job_output_dir: Path):
        self.settings = settings
        self.config = config
        self.job_output_dir = job_output_dir
        self.job_output_dir.mkdir(parents=True, exist_ok=True)

    def create(self, table_name: str) -> BaseWriter:
        if self.config.target == "database":
            return MySqlWriter(table_name, self.settings)

        extension = self.config.export_format.lower()
        output_path = self.job_output_dir / f"{table_name}.{extension if extension != 'json' else 'jsonl'}"
        if self.config.export_format == "sql":
            return SqlFileWriter(table_name, output_path)
        if self.config.export_format == "csv":
            return CsvFileWriter(table_name, output_path)
        return JsonLinesWriter(table_name, output_path)

    def create_auxiliary_files(self):
        if self.config.target != "file" or self.config.export_format != "csv":
            return []

        dumps = []
        for table_name, columns in TABLE_COLUMNS.items():
            if table_name not in self.config.selected_tables:
                continue
            csv_path = self.job_output_dir / f"{table_name}.csv"
            dump_path = self.job_output_dir / f"load_{table_name}.dump"
            dump_path.write_text(
                "\n".join(
                    [
                        "SET FOREIGN_KEY_CHECKS=0;",
                        (
                            f"LOAD DATA LOCAL INFILE '{csv_path.as_posix()}' "
                            f"INTO TABLE {table_name} "
                            "FIELDS TERMINATED BY ',' "
                            "OPTIONALLY ENCLOSED BY '\"' "
                            "LINES TERMINATED BY '\\n' "
                            "IGNORE 1 LINES "
                            f"({', '.join(columns)});"
                        ),
                        "SET FOREIGN_KEY_CHECKS=1;",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            dumps.append(dump_path)
        return dumps


def _sql_value(value):
    if value is None:
        return "NULL"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (date, datetime)):
        return f"'{value.isoformat()}'"
    escaped = str(value).replace("\\", "\\\\").replace("'", "\\'")
    return f"'{escaped}'"
