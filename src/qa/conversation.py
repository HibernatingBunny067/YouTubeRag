from typing import List,Optional,Dict,Union
from functools import lru_cache
try:
    from langchain_classic.schema import Document
except ModuleNotFoundError:
    from langchain.schema import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_groq import ChatGroq
from langchain_chroma import Chroma
from ..indexing.vectorstore import get_candidates
from .prompts import CHAT_PROMPT, REWRITE_PROMPT
from ..logger import get_logger
from src.models import models
from enum import Enum
from dotenv import load_dotenv
import os

load_dotenv()

logger = get_logger(__name__)

class roles(Enum):
    ASSISTANT = "assistant"
    USER = "user"

# region [API Validation]
def get_groq_api_key() -> str:
    api_key = os.getenv("GROQ_API_KEY")
    
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in environment variables.")
    return api_key

def get_llm() -> ChatGroq:
    api_key = get_groq_api_key()

    try:
        llm = ChatGroq(
            ## allow it to detect the API in the env variables
            model = models.CHAT
        )
        return llm
    except Exception as e:
        raise RuntimeError(f"Failed to initialized ChatGroq: {str(e)}")

def verify_llm(llm:ChatGroq) -> bool:
    try:
        response = llm.invoke("Hello")
        return True
    except Exception as e:
        raise RuntimeError(f"Groq API verification failed: {str(e)}")

@lru_cache(maxsize=1)
def load_verified_llm() -> ChatGroq:
    llm = get_llm()
    verify_llm(llm)
    return llm

# endregion

# region [RERANKER]
@lru_cache(maxsize=1)
def get_reranker():
    try:
        from sentence_transformers import CrossEncoder
        return CrossEncoder(models.RERANKER, cache_folder="./artifacts/reranker")
    except Exception as e:
        logger.warning("Reranker unavailable. Falling back to retrieved order.")
        return None

def rerank(query:str,docs:List[Document],top_k:int = 4) -> Union[List[Document],List]:
    if not docs:
        return []
    reranker = get_reranker()
    if reranker is None:
        return docs[:top_k]
    pairs = [(query,doc.page_content) for doc in docs]
    scores = reranker.predict(pairs)

    ranked = sorted(zip(docs,scores),key=lambda x:x[1], reverse=True)
    return [doc for doc,_ in ranked[:top_k]]
# endregion

#region [REWRITING QUERY]
def rewrite_query(query:str,
                  videos:List[str],
                  history:Optional[List[Dict]] = None) -> str:
    if not history:
        return query

    history = history[-6:]

    history_text = format_history(history)

    llm = load_verified_llm()
    chain = REWRITE_PROMPT | llm | StrOutputParser()

    rewritten = chain.invoke({
        "history":history_text,
        "video_titles": videos,
        "query":query
    })
    return rewritten.strip()
# endregion

# region [RETRIEVAL]
def retrieve_context(query:str,vector_store:Chroma,video_id:Optional[str]=None):
    docs = get_candidates(
        vector_store,
        query,
        "mmr",
        k = 6,
        filter = {"video_id":video_id} if video_id else None
    )
    docs = rerank(query,docs)
    return docs
# endregion

# region [CONTEXT]
def format_context(docs:List[Document]):
    context = []

    for doc in docs:
        start = int(doc.metadata["start"])
        text = doc.page_content.strip()

        context.append(f"[{start}s] {text}")

    return "\n\n".join(context)
# endregion

# region [SOURCE FORMATTING]
def format_source(docs:List[Document]) -> List[str]:
    sources = []

    for doc in docs:
        video_id = doc.metadata["video_id"]
        start = doc.metadata["start"]

        link = f"https://youtube.com/watch?v={video_id}&t={start}"

        sources.append(link)

    return sources
# endregion

#region [HISTORY FORMATING]
def format_history(history:Optional[List[Dict]]) -> str:
    if not history:
        return ""
    
    history = history[-6:]

    return "\n".join(
        f"{roles.USER.value if m['role'] == roles.USER.value else roles.ASSISTANT.value}: {m['content']}"
        for m in history
    )
#endregion

# region [ANSWER GENERATION]
def generate_answer(query:str,
                    docs:List[Document],
                    history:Optional[List[Dict]]) -> str:
    if not docs:
        return "I don't know"
    
    context = format_context(docs)
    metadata = extract_metadata(docs)
    first_video = next(iter(metadata.values()),{})
    title = first_video.get("title","")
    description = first_video.get("description","")
    history_text = format_history(history)

    llm = load_verified_llm()
    chain = CHAT_PROMPT | llm | StrOutputParser()

    response = chain.invoke({
        "title":title,
        "description": description,
        "conversation_history": history_text,
        "context":context,
        "query":query
    })

    return response
# endregion

# region [META-DATA EXTRACTION]
def extract_metadata(docs:List[Document]) -> Dict:
    videos = {}

    for doc in docs:
        vid = doc.metadata["video_id"]

        if vid not in videos:
            videos[vid] = {
                "title":doc.metadata.get("title",""),
                "timestamps":[]
            }
        videos[vid]["timestamps"].append(int(doc.metadata["start"]))
        videos[vid]["description"] = doc.metadata.get("description","")
    return videos
# endregion

# region [FINAL API]
def chat(query:str,
         vector_store:Chroma,
         videos:str,
         video_id:Optional[str]= None,
         history:Optional[List[Dict]] = None) -> Dict:
    logger.info(f'Query received: {query}')
    rewritten_query = rewrite_query(query,videos,history)

    logger.info(f"Rewritten query: {rewritten_query}")
    docs = retrieve_context(rewritten_query,vector_store,video_id)

    logger.info(f'Retrieved {len(docs)} documents')
    if not docs:
        return {
            "answer":"I don't know",
            "sources":[],
            "docs":[],
            "rewritten_query":rewritten_query
        }

    answer = generate_answer(query,docs,history)

    sources = format_source(docs)

    return {
        "answer":answer,
        "sources":sources,
        "docs":docs,
        "rewritten_query":rewritten_query
    }
# endregion
