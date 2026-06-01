import json
import os
import threading
import uuid
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any

from app.config import MAX_CONCURRENT_JOBS, TRANSCRIPT_DIR
from app.services.audio_service import convert_to_wav_16k_mono, validate_audio_duration
from app.services.transcribe_service import transcribe_file

logger = logging.getLogger(__name__)
os.makedirs(TRANSCRIPT_DIR, exist_ok=True)


class JobStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._jobs: Dict[str, Dict[str, Any]] = {}

    def create(self, input_path: str) -> str:
        job_id = str(uuid.uuid4())
        with self._lock:
            self._jobs[job_id] = {
                "job_id": job_id,
                "status": "queued",
                "input_path": input_path,
                "error": None,
                "transcript_id": None,
            }
        return job_id

    def get(self, job_id: str):
        with self._lock:
            return self._jobs.get(job_id)

    def update(self, job_id: str, **kwargs):
        with self._lock:
            if job_id not in self._jobs:
                return
            self._jobs[job_id].update(kwargs)


job_store = JobStore()
executor = ThreadPoolExecutor(max_workers=MAX_CONCURRENT_JOBS)


def run_job(job_id: str):
    job = job_store.get(job_id)
    if not job:
        return

    input_path = job["input_path"]
    logger.info("Job %s started", job_id)
    job_store.update(job_id, status="processing")

    try:
        wav_path = convert_to_wav_16k_mono(input_path)
        validate_audio_duration(wav_path)

        result = transcribe_file(wav_path)

        transcript_id = str(uuid.uuid4())
        out_path = os.path.join(TRANSCRIPT_DIR, f"{transcript_id}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        job_store.update(job_id, status="done", transcript_id=transcript_id)
        logger.info("Job %s done with transcript %s", job_id, transcript_id)
    except Exception as exc:
        logger.exception("Job %s failed", job_id)
        job_store.update(job_id, status="failed", error=str(exc))


def enqueue_job(input_path: str) -> str:
    job_id = job_store.create(input_path)
    executor.submit(run_job, job_id)
    return job_id
