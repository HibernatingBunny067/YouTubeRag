from dataclasses import dataclass

@dataclass(frozen=True)
class models:
    CHAT = "llama-3.3-70b-versatile"
    EMBEDDINGS = "nomic-embed-text:v1.5"
    RERANKER = "cross-encoder/ms-marco-MiniLM-L-6-v2"