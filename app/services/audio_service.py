import os
import uuid
import subprocess
from fastapi import UploadFile, HTTPException
from app.config import (
    UPLOAD_DIR,
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE_BYTES,
    MAX_AUDIO_DURATION_SEC,
)

os.makedirs(UPLOAD_DIR, exist_ok=True)


def save_upload_file(file: UploadFile) -> str:
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Unsupported file format")

    file_id = str(uuid.uuid4())
    output_path = os.path.join(UPLOAD_DIR, f"{file_id}{ext}")

    size = 0
    with open(output_path, "wb") as f:
        while True:
            chunk = file.file.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > MAX_FILE_SIZE_BYTES:
                f.close()
                os.remove(output_path)
                raise HTTPException(
                    status_code=413,
                    detail=f"File too large. Max {MAX_FILE_SIZE_BYTES // (1024 * 1024)}MB",
                )
            f.write(chunk)

    return output_path


def convert_to_wav_16k_mono(input_path: str) -> str:
    output_path = f"{input_path}.wav"
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        input_path,
        "-ac",
        "1",
        "-ar",
        "16000",
        "-vn",
        output_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return output_path


def get_audio_duration_sec(path: str) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(result.stdout.strip())


def validate_audio_duration(path: str):
    duration = get_audio_duration_sec(path)
    if duration > MAX_AUDIO_DURATION_SEC:
        raise HTTPException(
            status_code=413,
            detail=f"Audio too long. Max {MAX_AUDIO_DURATION_SEC} seconds",
        )
