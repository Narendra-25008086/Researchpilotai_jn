from langchain_groq import ChatGroq
from utils.helper import get_env, invoke_with_fallback
from utils.prompts import planner_prompt

llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    api_key=get_env("GROQ_API_KEY"),
    temperature=0.2
)

def planner_agent(topic):
    prompt = planner_prompt(topic)
    return invoke_with_fallback(llm, prompt, temperature=0.2)