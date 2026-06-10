import os
from typing import List,Literal,Dict
try:
    from langchain_classic.schema import Document
except ModuleNotFoundError:
    from langchain.schema import Document
from langchain_chroma import Chroma
from src.models import models

def get_embeddings():
    try:
        from langchain_ollama import OllamaEmbeddings
    except ModuleNotFoundError as e:
        raise RuntimeError(
            "Missing dependency: langchain_ollama. Install it to use vector search."
        ) from e
    embedding_model = models.EMBEDDINGS
    return OllamaEmbeddings(model=embedding_model)

def get_vector_store(docs:List[Document],persist_dir:str = "./chroma_db") -> Chroma: 
    embeddings = get_embeddings()
    if os.path.exists(persist_dir):
        vs = load_vector_store(persist_dir)
    else:
        vs = Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        persist_directory=persist_dir
    )
    return vs

def load_vector_store(persist_dir = "chroma_db"):
    embeddings = get_embeddings()
    return Chroma(
        persist_directory=persist_dir,
        embedding_function=embeddings
    )

def get_candidates(vector_store:Chroma,
                        query:str,
                        type:Literal["similarity","mmr"] = "similarity",
                        k:int = 6,
                        filter=None) -> List[Document]:
    kwargs:Dict = {"k":k}
    if filter:
        kwargs["filter"] = filter

    if type.lower() == "similarity":
        return vector_store.similarity_search(query,**kwargs)
    elif type.lower() == "mmr":
        return vector_store.max_marginal_relevance_search(
            query,
            k,
            max(10,k*3),
            filter=filter)
    else:
        raise ValueError(f"Invalid search type: {type}")
