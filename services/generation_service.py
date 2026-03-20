from __future__ import annotations

import logging
import time

from config import AppSettings, GenerationConfig
from generators import (
    generate_departments,
    generate_dept_emp,
    generate_dept_manager,
    generate_employees,
    generate_salaries,
    generate_titles,
)
from services.db_writer import WriterFactory
from services.validator import validate_generation_relationships
from utils.dirty import DirtyDataInjector
from utils.faker_provider import NameProvider


LOGGER = logging.getLogger(__name__)
TABLE_ORDER = ["departments", "employees", "dept_emp", "dept_manager", "salaries", "titles"]


class GenerationService:
    def __init__(self, settings: AppSettings, job_store):
        self.settings = settings
        self.job_store = job_store

    def run_job(self, job_id: str, config: GenerationConfig):
        started = time.perf_counter()
        output_dir = self.settings.output_dir / job_id
        self.job_store.mark_running(job_id, output_dir)
        LOGGER.info("Starting generation job %s", job_id)

        try:
            name_provider = NameProvider(config.seed)
            needs_departments = any(table in config.selected_tables for table in ("departments", "dept_emp", "dept_manager"))
            departments = list(generate_departments(config.department_count)) if needs_departments else []
            validate_generation_relationships(config, departments)

            dirty_injector = DirtyDataInjector(
                seed=config.seed,
                dirty_percent=config.dirty_data_percent,
                dirty_tables=config.dirty_data_tables,
            )
            writer_factory = WriterFactory(self.settings, config, output_dir)
            total_rows = sum(config.table_counts[table] for table in config.selected_tables)
            generated_rows = 0
            created_files = []
            dirty_row_counts: dict[str, int] = {}

            for table_name in TABLE_ORDER:
                if table_name not in config.selected_tables:
                    continue

                generator = self._generator_for(table_name, config, name_provider, departments)
                writer = writer_factory.create(table_name)
                table_total = config.table_counts[table_name]
                table_generated = 0
                buffer: list[dict] = []
                flush_size = config.batch_size if config.mode == "bulk_insert" else min(config.batch_size, 1000)

                table_dirty_count = 0
                self.job_store.update_progress(job_id, current_table=table_name)
                for row_index, row in enumerate(generator):
                    row = dirty_injector.dirty_row(table_name, row, row_index)
                    buffer.append(row)
                    if len(buffer) >= flush_size:
                        writer.write_rows(buffer)
                        count = len(buffer)
                        generated_rows += count
                        table_generated += count
                        buffer.clear()
                        self.job_store.update_progress(
                            job_id,
                            generated_rows=generated_rows,
                            total_rows=total_rows,
                            current_table=table_name,
                            table_progress={table_name: table_generated, "expected": table_total},
                        )

                if buffer:
                    writer.write_rows(buffer)
                    count = len(buffer)
                    generated_rows += count
                    table_generated += count
                    buffer.clear()
                    self.job_store.update_progress(
                        job_id,
                        generated_rows=generated_rows,
                        total_rows=total_rows,
                        current_table=table_name,
                        table_progress={table_name: table_generated, "expected": table_total},
                    )
                dirty_row_counts[table_name] = table_dirty_count
                writer.close()
                if writer.output_path is not None:
                    created_files.append(writer.output_path.name)

            for auxiliary_file in writer_factory.create_auxiliary_files():
                created_files.append(auxiliary_file.name)

            elapsed = time.perf_counter() - started
            metrics = {
                "elapsed_seconds": round(elapsed, 2),
                "rows_per_second": round(generated_rows / elapsed, 2) if elapsed else generated_rows,
                "seconds_per_million": round((elapsed / generated_rows) * 1_000_000, 2) if generated_rows else 0,
                "memory_strategy": f"chunked generation ({config.batch_size:,} rows)",
            }
            warnings = []
            if config.export_format == "json":
                warnings.append("El formato JSON se exporta como JSON Lines (.jsonl) para soportar streaming masivo.")

            self.job_store.complete_job(
                job_id,
                output_dir=output_dir,
                files=created_files,
                metrics=metrics,
                warnings=warnings,
            )
            LOGGER.info("Finished generation job %s with %s rows", job_id, generated_rows)
        except Exception as exc:  # pragma: no cover - exercised in runtime
            LOGGER.exception("Generation job %s failed", job_id)
            self.job_store.fail_job(job_id, str(exc))

    def _generator_for(self, table_name: str, config: GenerationConfig, name_provider: NameProvider, departments):
        if table_name == "departments":
            return generate_departments(config.department_count)
        if table_name == "employees":
            return generate_employees(config, name_provider)
        if table_name == "dept_emp":
            return generate_dept_emp(config, departments)
        if table_name == "dept_manager":
            return generate_dept_manager(config, departments)
        if table_name == "salaries":
            return generate_salaries(config)
        if table_name == "titles":
            return generate_titles(config)
        raise ValueError(f"Unknown table: {table_name}")
