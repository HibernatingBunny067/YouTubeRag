import warnings
warnings.filterwarnings("ignore")
from youtube_transcript_api import YouTubeTranscriptApi,YouTubeTranscriptApiException,FetchedTranscript
import yt_dlp
from typing import List, TypedDict, Set, Optional
import re
import html
from src.schemas import IngestedVideo, TranscriptChunk, VideoMetadata

ytt:YouTubeTranscriptApi = YouTubeTranscriptApi()
pattern:str = r"(?:youtube\.com\/(?:watch\?v=|embed\/)|youtu\.be\/)([0-9A-Za-z_-]{11})"
FILLERS:Set[str] = {"uh","um","you know","like"}


class RawSegment(TypedDict):
    text: str
    start: float
    end: float
    chunk_id: int


def get_video_id(url:str) -> Optional[str]:
    match = re.search(pattern,url)
    return match.group(1) if match else None

def get_video_transcript(video_id:str) -> Optional[FetchedTranscript]:
    try:
        return ytt.fetch(video_id,languages=["en"])
    except YouTubeTranscriptApiException as e:
        print(f"error fetching transcript:{e}")
        return None

def get_video_metadata(url:str) -> VideoMetadata:
    with yt_dlp.YoutubeDL({}) as ydl:
        info = ydl.extract_info(url,download=False)

    return VideoMetadata(
        video_id=get_video_id(url),
        title=info.get("title") or "",
        author=info.get("uploader") or "",
        length=info.get("duration") or 0,
        description=clean_description(info.get("description")), ##later I will implement summarising this by an LLM before adding to the data
        url=url
    )


def clean_text(text:str) -> str:
    text = html.unescape(text)
    text = text.replace("\n"," ").strip()
    text = re.sub(r"\s+"," ",text)
    return remove_fillers(text)

def remove_fillers(text:str) -> str:
    for phrase in FILLERS:
        text = re.sub(rf"\b{phrase}\b","",text,flags=re.IGNORECASE)
    return text

def clean_description(text: str) -> str:
    if not text:
        return ""
    #remove unecessary escape sequences 
    text = html.unescape(text)

    # remove URLs
    text = re.sub(r"http\S+", "", text)

    # remove timestamps
    text = re.sub(r"\b\d{1,2}:\d{2}(?::\d{2})?\b", "", text)

    # remove markdown symbols
    text = re.sub(r"[*_`#>-]", "", text)

    # remove hashtags
    text = re.sub(r"#\w+", "", text)

    # normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text

def parse_transcript(transcript:Optional[FetchedTranscript],video_url:str) -> IngestedVideo:
    data:List[RawSegment] = []
    metadata = get_video_metadata(video_url)
    if transcript is None:
        return IngestedVideo(metadata=metadata, transcript=[])
    for snippet in transcript.snippets:
        data.append({
            "text":clean_text(snippet.text),
            "start":snippet.start,
            "end":snippet.start + snippet.duration,
        })
    merged = merge_segments(data)

    transcript_chunks = [TranscriptChunk(**chunk) for chunk in merged]
    return IngestedVideo(metadata=metadata, transcript=transcript_chunks)

def merge_segments(
    data:List[RawSegment],max_gap:float=1.0,max_duration:float = 30.0
) -> List[RawSegment]:
    """
    Takes the raw extracted YouTube transcript and chunks it based on maximum gap and max duration constraints to give consistent chunks with clear chunk_ids that can be directly integrated with the vector store
    """
    if not data:
        return []
    merged = []
    buffer = data[0].copy()

    for curr in data[1:]:
        gap = curr["start"] - buffer["end"]
        duration = curr["end"] - buffer["start"]

        if gap <= max_gap and duration <= max_duration:
            buffer["text"] += " " + curr["text"]
            buffer["end"] = curr["end"]
        else:
            merged.append(buffer)
            buffer = curr.copy()
    merged.append(buffer)
    for idx,chunk in enumerate(merged):
        chunk["chunk_id"] = idx
    return merged
