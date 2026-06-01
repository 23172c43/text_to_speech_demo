from pydantic import BaseModel
from typing import List, Optional


class WordItem(BaseModel):
    word: str
    start: float
    end: float


class SegmentItem(BaseModel):
    start: float
    end: float
    text: str
    words: List[WordItem] = []


class TranscriptResponse(BaseModel):
    language: Optional[str] = None
    duration: Optional[float] = None
    text: str
    segments: List[SegmentItem]


class JobCreateResponse(BaseModel):
    job_id: str
    status: str


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    error: Optional[str] = None
    transcript_id: Optional[str] = None
