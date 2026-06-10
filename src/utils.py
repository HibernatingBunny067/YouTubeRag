from typing import Any,Dict,List
import pickle as pkl
import json
import os

def store_obj(obj:Any,filename:str) -> None:
    os.makedirs('./artifacts',exist_ok=True)
    if isinstance(obj,(dict,list)):
        with open(f"./artifacts/{filename}","w") as f:
            json.dump(obj,f)
    else:
        with open(f"./artifacts/{filename}","wb") as f:
            pkl.dump(obj,f)

def store_transcripts(data:List[Dict],video_id:str) -> None:
    os.makedirs("./artifacts/transcripts",exist_ok=True)
    if not data:
        return
    
    with open(f"./artifacts/transcripts/{video_id}.json","w") as f:
        json.dump(data,f)
    
def load_transcripts(url:str) -> None:
    pass

