from langchain_groq import ChatGroq
from utils.helper import get_env, invoke_with_fallback
from utils.prompts import fact_check_prompt

llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    api_key=get_env("GROQ_API_KEY"),
    temperature=0
)

VALID_VERDICTS = {"VERIFIED", "WEAK", "CONFLICT"}

def fact_check_agent(critique):
    prompt = fact_check_prompt(critique)
    verdict = invoke_with_fallback(llm, prompt, temperature=0).strip().upper()
    for v in VALID_VERDICTS:
        if v in verdict:
            return v
    return "WEAK"