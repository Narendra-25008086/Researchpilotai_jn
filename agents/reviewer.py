from langchain_groq import ChatGroq
from utils.helper import get_env, invoke_with_fallback
from utils.prompts import reviewer_prompt

llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    api_key=get_env("GROQ_API_KEY"),
    temperature=0.4
)

def reviewer_agent(report):
    prompt = reviewer_prompt(report)
    return invoke_with_fallback(llm, prompt, temperature=0.4)