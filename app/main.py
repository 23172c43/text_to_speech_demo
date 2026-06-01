import os
import json
import logging
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.schemas import (
    TranscriptResponse,
    JobCreateResponse,
    JobStatusResponse,
)
from app.config import TRANSCRIPT_DIR
from app.services.audio_service import save_upload_file
from app.services.job_service import enqueue_job, job_store
from app.services.cleanup_service import start_cleanup_daemon

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Whisper Transcript API")
os.makedirs(TRANSCRIPT_DIR, exist_ok=True)


@app.on_event("startup")
def on_startup():
    start_cleanup_daemon()
    logger.info("Cleanup daemon started")


@app.get("/")
def index():
    return FileResponse("web/index.html")


app.mount("/web", StaticFiles(directory="web"), name="web")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/jobs", response_model=JobCreateResponse)
def create_job(file: UploadFile = File(...)):
    input_path = save_upload_file(file)
    job_id = enqueue_job(input_path)
    logger.info("Created job %s for %s", job_id, file.filename)
    return {"job_id": job_id, "status": "queued"}


@app.get("/jobs/{job_id}", response_model=JobStatusResponse)
def get_job_status(job_id: str):
    job = job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "job_id": job["job_id"],
        "status": job["status"],
        "error": job.get("error"),
        "transcript_id": job.get("transcript_id"),
    }


@app.get("/jobs/{job_id}/result", response_model=TranscriptResponse)
def get_job_result(job_id: str):
    job = job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job["status"] == "failed":
        raise HTTPException(status_code=400, detail=job.get("error") or "Job failed")
    if job["status"] != "done":
        raise HTTPException(status_code=409, detail="Job not completed")

    transcript_id = job.get("transcript_id")
    path = os.path.join(TRANSCRIPT_DIR, f"{transcript_id}.json")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Transcript not found")

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@app.get("/transcripts/{transcript_id}", response_model=TranscriptResponse)
def get_transcript(transcript_id: str):
    path = os.path.join(TRANSCRIPT_DIR, f"{transcript_id}.json")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Transcript not found")

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
