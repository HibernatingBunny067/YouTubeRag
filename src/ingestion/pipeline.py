from .transcript_utils import (
    get_video_id, 
    get_video_transcript, 
    parse_transcript)
from .storage import store_transcript
from src.schemas import IngestedVideo


class IngestionError(Exception):
    pass


class InvalidYouTubeUrlError(IngestionError):
    pass


class TranscriptUnavailableError(IngestionError):
    pass


class TranscriptStorageError(IngestionError):
    pass


def ingest_video(url:str) -> IngestedVideo:

    if not url or not url.strip():
        raise InvalidYouTubeUrlError("Empty URL provided.")

    video_id = get_video_id(url)
    if not video_id:
        raise InvalidYouTubeUrlError(
            "Invalid YouTube URL. Could not extract video ID."
        )
    transcript = get_video_transcript(video_id)
    if transcript is None:
        raise TranscriptUnavailableError(
            "Transcript unavailable for this video."
        )

    try:
        data = parse_transcript(transcript,url)
    except Exception as e:
        raise IngestionError(f"Failed to parse transcript: {e}") from e

    try:
        store_transcript(data, video_id)
    except Exception as e:
        raise TranscriptStorageError(
            f"Failed to persist transcript for video_id={video_id}: {e}"
        ) from e

    return data
