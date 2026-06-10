try:
    from langchain_classic.schema import Document
except ModuleNotFoundError:
    from langchain.schema import Document
from typing import List
from src.schemas import IngestedVideo

def to_documents(data:IngestedVideo) -> List[Document]:
    meta = data.metadata
    chunks = data.transcript

    docs = []

    for chunk in chunks:
        docs.append(
            Document(
                page_content=chunk["text"],
                metadata = {
                    "video_id":meta.video_id,
                    "title":meta.title,
                    "start":chunk.start,
                    "end":chunk.end,
                    "chunk_id":chunk.chunk_id,
                    "description":meta.description[:500]
                }
            )
        )
    return docs
