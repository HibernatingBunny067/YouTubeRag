# import warnings
# warnings.filterwarnings('ignore')
import streamlit as st
from dotenv import load_dotenv
from src import (
    ingest_video,
    to_documents,
    get_vector_store,
    chat,
    roles,
    get_logger
)
from app_utils import video_exists,video_titles
load_dotenv()
logger = get_logger("app")
#TODO
## 1. Add caching
## 2. Add video_id based caching in vector_store and divide collections for separate videos 
## 3. Fix the UI/UX
##    - add streaming
## 4. Multi Video Support 
## 5. Use sentence transformers for embeddings instead of Ollama for minimal cloud env setup 
## 6. current video storage and all video options


def main() -> None:
    st.set_page_config(
        page_title="YouTube QA Bot",
        page_icon="👾",
        layout="centered",
        initial_sidebar_state="auto"
    )

    st.title(
        "Chat with your YouTube Videos",
        text_alignment="center"
    )

    if "vector_store" not in st.session_state:
        st.session_state.vector_store = None
    
    if "history" not in st.session_state:
        st.session_state.history = []
    
    if "current_video_id" not in st.session_state:
        st.session_state.current_video_id = None

    if "videos" not in st.session_state:
        st.session_state.videos = {}

    with st.sidebar:
        st.subheader("Load Video")

        url = st.text_input("Enter YouTube URL")

        if st.button("Process Video"):
            if not url:
                st.warning("Please enter a URL")
            else:
                logger.info(f"User submitted URL: {url}")
                with st.spinner("Processing..."):
                    try:
                        data = ingest_video(url)
                        video_id = data.metadata.video_id
                        st.session_state.current_video_id = video_id
                    except Exception as e:
                        logger.error("Failed to process video",exc_info=True)
                        st.warning(str(e))
                        st.stop()

                    st.session_state.videos[video_id] = {
                        "title":data.metadata.title,
                        "url":data.metadata.url
                    }
                    docs = to_documents(data)

                    if st.session_state.vector_store is not None:
                        vs = st.session_state.vector_store

                        if not video_exists(vs,video_id):
                            vs.add_documents(docs)
                        else:
                            st.info('Video already processed.')
                    else:
                        vs = get_vector_store(docs)


                    st.session_state.vector_store = vs

                st.success("Video ready!")
            
            st.subheader('Your videos')

            for vid,data in st.session_state.videos.items():
                if st.button(data['title'],key=vid):
                    st.session_state.current_video_id = vid

    query = st.text_input("Ask a question.")
    mode = st.selectbox("Search mode",['Current Video','All Videos'])

    video_filter = (
        st.session_state.current_video_id
        if mode == 'Current Video'
        else None
    )
    ask = st.button("Ask",use_container_width=True,width='stretch')
    if ask:
        if st.session_state.vector_store is None:
            st.warning("Please process a video first !")
        else:
            with st.spinner("Thinking..."):
                print(st.session_state.videos)
                titles = video_titles(st.session_state.videos)
                response = chat(
                    query,
                    st.session_state.vector_store,
                    titles,
                    video_id=video_filter,
                    history=st.session_state.history
                )
            st.session_state.history.append({
                "role":roles.USER.value,
                "content":query
            })
            st.session_state.history.append({
                "role":roles.ASSISTANT.value,
                "content": response["answer"]
            })

    st.subheader("Chat")

    for msg in st.session_state.history:
        if msg["role"] == "user":
            st.markdown(f"**You:** {msg['content']}")
        else:
            st.markdown(f"**Bot:** {msg['content']}")

    if query and "response" in locals():
        st.subheader("Sources")

        for src in response["sources"]:
            st.markdown(f"- {src}")
            
if __name__ == "__main__":
    main()
