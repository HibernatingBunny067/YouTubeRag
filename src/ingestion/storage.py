import json
import os
from dataclasses import asdict

from src.schemas import IngestedVideo


def store_transcript(data: IngestedVideo, video_id: str) -> None:
    os.makedirs("./artifacts/transcripts", exist_ok=True)
    with open(f"./artifacts/transcripts/{video_id}.json", "w") as f:
        json.dump(asdict(data), f)
