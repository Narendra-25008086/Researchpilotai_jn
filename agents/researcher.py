from langchain_openai import ChatOpenAI
from utils.helper import get_env
from utils.prompts import researcher_prompt

llm = ChatOpenAI(
    model="gpt-4.1-mini",
    api_key=get_env("OPENAI_API_KEY"),
    temperature=0.3
)

def research_agent(topic, outline=""):
    prompt = researcher_prompt(topic, outline)
    response = llm.invoke(prompt)
    return response.content