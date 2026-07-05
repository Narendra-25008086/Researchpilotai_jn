from langchain_openai import ChatOpenAI
from utils.helper import get_env
from utils.prompts import translation_prompt

llm = ChatOpenAI(
    model="gpt-4.1-mini",
    api_key=get_env("OPENAI_API_KEY"),
    temperature=0.2
)

def translation_agent(report, target_language):
    prompt = translation_prompt(report, target_language)
    response = llm.invoke(prompt)
    return response.content
