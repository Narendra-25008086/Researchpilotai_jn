"""
Supervisor for the multi-agent research pipeline.

Looks at the critic's review and decides whether the research notes are
solid enough to hand to the writer, or need one more research pass first.
Bounded to a single revision so a harsh critique can't loop forever.
"""

from langchain_groq import ChatGroq
from utils.helper import get_env

MAX_REVISIONS = 1

_supervisor_llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    api_key=get_env("GROQ_API_KEY"),
    temperature=0,
)


def supervisor_decide(state: dict) -> str:
    """Returns 'revise' or 'approve' based on the critique so far."""

    if state.get("revisions", 0) >= MAX_REVISIONS:
        return "approve"

    if state.get("fact_check") == "CONFLICT":
        return "revise"

    critique = state.get("critique", "")

    prompt = f"""You are the supervisor of a research pipeline.

Read the critique below and decide ONE word only:
- REVISE, if it flags missing information or serious gaps that another
  research pass should fix.
- APPROVE, if the notes are solid enough to write the final report.

Critique:
{critique}

Answer with exactly one word: REVISE or APPROVE.
"""

    response = _supervisor_llm.invoke(prompt)
    decision = response.content.strip().upper()

    return "revise" if "REVISE" in decision else "approve"
