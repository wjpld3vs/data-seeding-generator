from __future__ import annotations

import logging
from pathlib import Path
from threading import Thread

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, send_from_directory, url_for

from config import SETTINGS
from services.generation_service import GenerationService
from services.job_store import JOB_STORE
from services.validator import ValidationError, build_generation_config


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = SETTINGS.secret_key
    app.config["JSON_SORT_KEYS"] = False

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    generation_service = GenerationService(SETTINGS, JOB_STORE)

    @app.get("/")
    def index():
        return render_template("index.html", settings=SETTINGS, default_counts=_default_counts())

    @app.post("/generate")
    def generate():
        try:
            config = build_generation_config(request.form, SETTINGS)
        except ValidationError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("index"))

        job = JOB_STORE.create_job(config)
        worker = Thread(
            target=generation_service.run_job,
            args=(job["id"], config),
            daemon=True,
        )
        worker.start()
        return redirect(url_for("job_detail", job_id=job["id"]))

    @app.get("/jobs/<job_id>")
    def job_detail(job_id: str):
        job = JOB_STORE.get_job(job_id)
        if not job:
            abort(404)
        return render_template("job.html", job_id=job_id, job=job)

    @app.get("/api/jobs/<job_id>")
    def job_status(job_id: str):
        job = JOB_STORE.get_job(job_id)
        if not job:
            abort(404)
        return jsonify(job)

    @app.get("/downloads/<job_id>/<path:filename>")
    def download(job_id: str, filename: str):
        job = JOB_STORE.get_job(job_id)
        if not job or job["status"] not in {"completed", "completed_with_warnings"}:
            abort(404)

        output_dir = Path(job["output_dir"])
        file_path = output_dir / filename
        if not file_path.exists():
            abort(404)
        return send_from_directory(output_dir, filename, as_attachment=True)

    return app


def _default_counts() -> dict[str, int]:
    return {
        "departments": 12,
        "employees": 10000,
        "dept_emp": 18000,
        "dept_manager": 24,
        "salaries": 32000,
        "titles": 18000,
    }


app = create_app()


if __name__ == "__main__":
    app.run(
        host=SETTINGS.host,
        port=SETTINGS.port,
        debug=SETTINGS.debug,
        use_reloader=SETTINGS.use_reloader,
    )
