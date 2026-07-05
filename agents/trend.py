from langchain_openai import ChatOpenAI
from utils.helper import get_env
from utils.prompts import trend_prompt

llm = ChatOpenAI(
    model="gpt-4.1-mini",
    api_key=get_env("OPENAI_API_KEY"),
    temperature=0.4
)

def trend_agent(topic):
    prompt = trend_prompt(topic)
    response = llm.invoke(prompt)
    return response.content
