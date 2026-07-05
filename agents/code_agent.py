from langchain_openai import ChatOpenAI
from utils.helper import get_env
from utils.prompts import code_prompt

llm = ChatOpenAI(
    model="gpt-4.1-mini",
    api_key=get_env("OPENAI_API_KEY"),
    temperature=0.2
)

def code_agent(topic, report):
    prompt = code_prompt(topic, report)
    response = llm.invoke(prompt)
    return response.content
