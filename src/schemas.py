from dataclasses import dataclass
from typing import List


@dataclass
class VideoMetadata:
    video_id: str
    title: str
    author: str
    length: int
    description: str
    url: str


@dataclass
class TranscriptChunk:
    text: str
    start: float
    end: float
    chunk_id: int


@dataclass
class IngestedVideo:
    metadata: VideoMetadata
    transcript: List[TranscriptChunk]
