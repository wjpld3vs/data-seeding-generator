from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from pathlib import Path
from threading import Lock
from uuid import uuid4


class JobStore:
    def __init__(self):
        self._jobs: dict[str, dict] = {}
        self._lock = Lock()

    def create_job(self, config) -> dict:
        job_id = uuid4().hex[:12]
        payload = {
            "id": job_id,
            "status": "queued",
            "created_at": datetime.utcnow().isoformat() + "Z",
            "updated_at": datetime.utcnow().isoformat() + "Z",
            "progress_percent": 0.0,
            "generated_rows": 0,
            "total_rows": sum(config.table_counts[table] for table in config.selected_tables),
            "current_table": None,
            "table_counts": config.table_counts,
            "selected_tables": config.selected_tables,
            "files": [],
            "warnings": [],
            "metrics": {},
            "error": None,
            "output_dir": "",
        }
        with self._lock:
            self._jobs[job_id] = payload
            return deepcopy(payload)

    def get_job(self, job_id: str) -> dict | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return deepcopy(job) if job else None

    def mark_running(self, job_id: str, output_dir: Path):
        self._mutate(
            job_id,
            status="running",
            output_dir=str(output_dir),
        )

    def update_progress(self, job_id: str, **updates):
        with self._lock:
            job = self._jobs[job_id]
            job.update({k: v for k, v in updates.items() if v is not None})
            total_rows = job.get("total_rows") or 0
            generated_rows = job.get("generated_rows") or 0
            job["progress_percent"] = round((generated_rows / total_rows) * 100, 2) if total_rows else 100.0
            job["updated_at"] = datetime.utcnow().isoformat() + "Z"

    def complete_job(self, job_id: str, output_dir: Path, files: list[str], metrics: dict, warnings: list[str]):
        status = "completed_with_warnings" if warnings else "completed"
        self._mutate(
            job_id,
            status=status,
            progress_percent=100.0,
            output_dir=str(output_dir),
            files=files,
            metrics=metrics,
            warnings=warnings,
        )

    def fail_job(self, job_id: str, error_message: str):
        self._mutate(job_id, status="failed", error=error_message)

    def _mutate(self, job_id: str, **updates):
        with self._lock:
            job = self._jobs[job_id]
            job.update(updates)
            job["updated_at"] = datetime.utcnow().isoformat() + "Z"


JOB_STORE = JobStore()
