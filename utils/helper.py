import os
from dotenv import load_dotenv

load_dotenv()

def get_env(key):
    import os
    
    # 1. Try Streamlit secrets (Cloud / local secrets.toml)
    try:
        import streamlit as st
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass

    # 2. Try session state (your custom UI keys)
    try:
        import streamlit as st
        state_key_map = {
            "OPENAI_API_KEY": "custom_openai_key",
            "GROQ_API_KEY": "custom_groq_key",
            "GEMINI_API_KEY": "custom_gemini_key",
            "HUGGINGFACE_API_KEY": "custom_huggingface_key",
            "OPENROUTER_API_KEY": "custom_openrouter_key",
            "PLATFORM_CLAUDE_API_KEY": "custom_claude_key",
            "NEWS_API_KEY": "custom_news_key",
            "ALPHA_VANTAGE_API_KEY": "custom_alpha_key",
            "IMGBB_API_KEY": "custom_imgbb_key"
        }
        mapped_key = state_key_map.get(key)
        if mapped_key and mapped_key in st.session_state:
            return st.session_state[mapped_key]
    except Exception:
        pass

    # 3. Fallback to .env (local dev)
    value = os.getenv(key)

    if value:
        return value

    # ❌ If nothing found
    raise ValueError(f"{key} not found in secrets, session, or env")


def invoke_with_fallback(llm, prompt, temperature=0.2, fallback_model="gpt-4o-mini"):
    """
    Invoke `llm` (a LangChain chat model, e.g. ChatGroq) with `prompt`.
    If that call raises for any reason (rate limit, auth, network, etc.),
    fall back to an OpenAI model instead, reusing OPENAI_API_KEY that's
    already configured elsewhere in the app.

    Returns the response content as a plain string.
    """
    try:
        response = llm.invoke(prompt)
        return response.content if hasattr(response, "content") else response
    except Exception as primary_error:
        try:
            from langchain_openai import ChatOpenAI
            fallback_llm = ChatOpenAI(
                model=fallback_model,
                api_key=get_env("OPENAI_API_KEY"),
                temperature=temperature,
            )
            response = fallback_llm.invoke(prompt)
            return response.content if hasattr(response, "content") else response
        except Exception as fallback_error:
            raise RuntimeError(
                f"Both primary and fallback LLM invocations failed.\n"
                f"Primary error: {primary_error}\n"
                f"Fallback error: {fallback_error}"
            )