from langchain_core.prompts import ChatPromptTemplate

SYSTEM_PROMPT = """
You are an intelligent assistant answering questions about YouTube videos

Rules:
- Answer ONLY from the provided context
- Do NOT Hallucinate
- If answer is not present say, "I don't know"
"""

FOLLOW_UP_PROMPT = """
If the question is a follow-up(eg."why?", "how?", "what about that?"):
- Use conversation history to infer the full meaning
- Rewrite it mentally into a complete standalone question
"""

CHAT_PROMPT = ChatPromptTemplate.from_messages(
    [
    ("system",SYSTEM_PROMPT),
    ("system",FOLLOW_UP_PROMPT),
    ("system","Video Title: {title}"),
    ("system","Video Description: {description}"),
    ("system","Conversation History:\n{conversation_history}"),
    ("system","Context:{context}"),
    ("human","{query}")
    ]  
)

REWRITE_PROMPT = ChatPromptTemplate.from_messages([
    ("system","Rewrite the user query into a complete standalon question."),
    ("system","Use history for context."),
    ("system","History:\n{history}"),
    ("system","Videos available:\n{video_titles}"),
    ("human","{query}"),
])