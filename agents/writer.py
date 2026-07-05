from langchain_openai import ChatOpenAI
from utils.helper import get_env
from utils.prompts import writer_prompt

llm = ChatOpenAI(
    model="gpt-4.1-mini",
    api_key=get_env("OPENAI_API_KEY"),
    temperature=0.3
)

def writer_agent(research_notes, critique):
    prompt = writer_prompt(research_notes, critique)
    response = llm.invoke(prompt)
    return response.content
