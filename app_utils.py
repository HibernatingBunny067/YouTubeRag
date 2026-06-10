from langchain_chroma import Chroma
from typing import Dict,List

def video_exists(vector_store:Chroma,video_id:str):
    results = vector_store.get(
        where={"video_id":video_id},
        limit=1
    )
    return len(results) > 0


def video_titles(videos_dict:Dict) -> str:
    return "\n".join(v[1]['title'] for v in videos_dict.items())