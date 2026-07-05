"""
LangGraph wiring for the ResearchPilot AI research pipeline:

    planner -> researcher -> critic -> fact_check
                                          -> supervisor --revise--> (back to researcher)
                                          --approve--> writer -> editor -> citation -> trend
                                          -> [code_agent?] -> [translation?] -> reviewer -> END

Optional stages (code_agent, translation) only run when the caller turns
them on via run_workflow(..., enable_code=True, enable_translation=True).

run_workflow(topic) is the single entry point app.py calls.
"""

from typing import TypedDict, Callable, Optional

from langgraph.graph import StateGraph, END

from agents.planner import planner_agent
from agents.researcher import research_agent
from agents.critic import critic_agent
from agents.fact_checker import fact_check_agent
from agents.writer import writer_agent
from agents.editor import editor_agent
from agents.citation import citation_agent
from agents.trend import trend_agent
from agents.code_agent import code_agent
from agents.translation import translation_agent
from agents.reviewer import reviewer_agent
from graph.supervisior import supervisor_decide


class ResearchState(TypedDict):
    topic: str
    outline: str
    notes: str
    critique: str
    fact_check: str
    final_report: str
    edited_report: str
    citations: str
    trend_analysis: str
    code_snippet: str
    translated_report: str
    reviewer_feedback: str
    revisions: int
    enable_code: bool
    enable_translation: bool
    target_language: str


def _planner_node(state: ResearchState) -> dict:
    return {"outline": planner_agent(state["topic"])}


def _research_node(state: ResearchState) -> dict:
    return {"notes": research_agent(state["topic"], state.get("outline", ""))}


def _critic_node(state: ResearchState) -> dict:
    return {"critique": critic_agent(state["notes"])}


def _fact_check_node(state: ResearchState) -> dict:
    return {"fact_check": fact_check_agent(state["critique"])}


def _writer_node(state: ResearchState) -> dict:
    return {"final_report": writer_agent(state["notes"], state["critique"])}


def _editor_node(state: ResearchState) -> dict:
    return {"edited_report": editor_agent(state["final_report"])}


def _citation_node(state: ResearchState) -> dict:
    return {"citations": citation_agent(state["topic"], state["edited_report"])}


def _trend_node(state: ResearchState) -> dict:
    return {"trend_analysis": trend_agent(state["topic"])}


def _code_node(state: ResearchState) -> dict:
    return {"code_snippet": code_agent(state["topic"], state["edited_report"])}


def _translation_node(state: ResearchState) -> dict:
    return {
        "translated_report": translation_agent(
            state["edited_report"], state.get("target_language", "English")
        )
    }


def _reviewer_node(state: ResearchState) -> dict:
    return {"reviewer_feedback": reviewer_agent(state["edited_report"])}


def _bump_revisions(state: ResearchState) -> dict:
    return {"revisions": state.get("revisions", 0) + 1}


def _route_after_fact_check(state: ResearchState) -> str:
    return supervisor_decide(state)


def _route_after_trend(state: ResearchState) -> str:
    if state.get("enable_code"):
        return "code"
    if state.get("enable_translation"):
        return "translation"
    return "reviewer"


def _route_after_code(state: ResearchState) -> str:
    if state.get("enable_translation"):
        return "translation"
    return "reviewer"


def build_graph():
    graph = StateGraph(ResearchState)

    graph.add_node("planner", _planner_node)
    graph.add_node("researcher", _research_node)
    graph.add_node("critic", _critic_node)
    graph.add_node("fact_check", _fact_check_node)
    graph.add_node("bump_revisions", _bump_revisions)
    graph.add_node("writer", _writer_node)
    graph.add_node("editor", _editor_node)
    graph.add_node("citation", _citation_node)
    graph.add_node("trend", _trend_node)
    graph.add_node("code_agent", _code_node)
    graph.add_node("translation", _translation_node)
    graph.add_node("reviewer", _reviewer_node)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "researcher")
    graph.add_edge("researcher", "critic")
    graph.add_edge("critic", "fact_check")

    graph.add_conditional_edges(
        "fact_check",
        _route_after_fact_check,
        {
            "revise": "bump_revisions",
            "approve": "writer",
        },
    )
    graph.add_edge("bump_revisions", "researcher")

    graph.add_edge("writer", "editor")
    graph.add_edge("editor", "citation")
    graph.add_edge("citation", "trend")

    graph.add_conditional_edges(
        "trend",
        _route_after_trend,
        {
            "code": "code_agent",
            "translation": "translation",
            "reviewer": "reviewer",
        },
    )
    graph.add_conditional_edges(
        "code_agent",
        _route_after_code,
        {
            "translation": "translation",
            "reviewer": "reviewer",
        },
    )
    graph.add_edge("translation", "reviewer")
    graph.add_edge("reviewer", END)

    return graph.compile()


_compiled_graph = None


def run_workflow(
    topic: str,
    enable_code: bool = False,
    enable_translation: bool = False,
    target_language: str = "English",
    progress_callback: Optional[Callable[[str], None]] = None,
) -> dict:
    """
    Runs the full ResearchPilot AI pipeline (see module docstring for order).

    Returns a dict with every field in ResearchState.

    progress_callback(node_name) is optional, called after each node
    finishes, so a Streamlit UI can show live status per agent.
    """
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()

    state: ResearchState = {
        "topic": topic,
        "outline": "",
        "notes": "",
        "critique": "",
        "fact_check": "",
        "final_report": "",
        "edited_report": "",
        "citations": "",
        "trend_analysis": "",
        "code_snippet": "",
        "translated_report": "",
        "reviewer_feedback": "",
        "revisions": 0,
        "enable_code": enable_code,
        "enable_translation": enable_translation,
        "target_language": target_language,
    }

    final_state = dict(state)
    for step in _compiled_graph.stream(state):
        for node_name, node_output in step.items():
            final_state.update(node_output)
            if progress_callback:
                progress_callback(node_name)

    return final_state
