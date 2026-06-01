from faster_whisper import WhisperModel
from app.config import (
    WHISPER_MODEL_SIZE,
    WHISPER_DEVICE,
    WHISPER_COMPUTE_TYPE,
    DEFAULT_LANGUAGE,
)

model = WhisperModel(
    WHISPER_MODEL_SIZE,
    device=WHISPER_DEVICE,
    compute_type=WHISPER_COMPUTE_TYPE,
)


def transcribe_file(wav_path: str):
    segments, info = model.transcribe(
        wav_path,
        language=DEFAULT_LANGUAGE,
        vad_filter=True,
        word_timestamps=True,
    )

    result_segments = []
    full_text = []

    for seg in segments:
        seg_text = seg.text.strip()
        full_text.append(seg_text)

        words = []
        if seg.words:
            for w in seg.words:
                words.append(
                    {
                        "word": w.word,
                        "start": float(w.start),
                        "end": float(w.end),
                    }
                )

        result_segments.append(
            {
                "start": float(seg.start),
                "end": float(seg.end),
                "text": seg_text,
                "words": words,
            }
        )

    return {
        "language": getattr(info, "language", None),
        "duration": float(getattr(info, "duration", 0) or 0),
        "text": " ".join(full_text).strip(),
        "segments": result_segments,
    }
