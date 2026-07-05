"""
Prompt templates for ResearchPilot AI's research pipeline.

Kept in one place so tone/structure can be tuned without touching agent
logic, and so each agents/*.py file stays focused on the LLM call itself.
"""


def planner_prompt(topic: str) -> str:
    return f"""You are a research planning assistant.

Given the topic below, propose a short outline (5-7 bullet headings) for
how the research should be structured. Do not research the content yet,
only plan the structure.

Topic:
{topic}

Return only the bullet list, nothing else.
"""


def researcher_prompt(topic: str, outline: str = "") -> str:
    outline_block = f"\nFollow this structure where it makes sense:\n{outline}\n" if outline else ""

    return f"""You are a professional research assistant.

Research the topic below and provide:

1. Introduction
2. Key Points
3. Advantages
4. Challenges
5. Future Scope
{outline_block}
Topic:
{topic}

Keep the response clear and well structured.
"""


def critic_prompt(research_notes: str) -> str:
    return f"""You are an expert research reviewer.

Review the following research notes.

Research Notes:
{research_notes}

Provide:

1. Strengths
2. Missing Information
3. Suggestions for Improvement

Keep the review concise and professional.
"""


def fact_check_prompt(critique: str) -> str:
    return f"""You are a fact-checking supervisor reading a critique of research notes.

Critique:
{critique}

Based only on this critique, classify the research notes with exactly ONE
of these words:
- VERIFIED, if the critique found the notes accurate and well supported.
- WEAK, if the critique found gaps, thin sourcing, or vague claims but no
  outright contradictions.
- CONFLICT, if the critique flagged contradictions, factual errors, or
  claims that dispute each other.

Answer with exactly one word: VERIFIED, WEAK, or CONFLICT.
"""


def writer_prompt(research_notes: str, critique: str) -> str:
    return f"""You are a professional report writer.

Using the research notes and critique below, create a polished report.

Research Notes:
{research_notes}

Critique:
{critique}

Write the report with the following sections:

# Title

# Introduction

# Main Discussion

# Advantages

# Challenges

# Conclusion

Keep the report professional and well formatted. Do not include a
References section, that is handled separately.
"""


def editor_prompt(report: str) -> str:
    return f"""You are a professional editor.

Improve the grammar, clarity, and tone of the report below. Keep the
same structure, headings, and meaning - do not remove information or
change the facts. Make it read naturally, like a polished human-written
report.

Report:
{report}

Return only the improved report.
"""


def citation_prompt(topic: str, report: str) -> str:
    return f"""You are a citation assistant.

Based on the topic and report below, suggest 4-6 plausible reference
sources (publication or organization name + a short description of what
it would cover) that a researcher could look up to support this report.
Be upfront that these are suggested starting points, not verified links,
since you cannot browse the web.

Topic:
{topic}

Report:
{report}

Format as a simple markdown list, each item: **Source name** - what it
would cover.
"""


def trend_prompt(topic: str) -> str:
    return f"""You are a trend and forecasting analyst.

For the topic below, provide:

1. Past Trends - how this topic has evolved recently
2. Current State - where things stand now
3. Future Predictions - plausible near-term developments

Topic:
{topic}

Be clear that predictions are informed estimates, not certainties. Keep
it concise and structured with the three headings above.
"""


def code_prompt(topic: str, report: str) -> str:
    return f"""You are a data/code assistant supporting a research report.

Topic:
{topic}

Report summary:
{report}

Write a short, runnable Python snippet that would help analyze or
visualize data relevant to this topic (e.g. a pandas/matplotlib sketch).
Keep it under 40 lines, include brief comments, and note any real data
source the user would need to plug in.

Return only the code block.
"""


def translation_prompt(report: str, target_language: str) -> str:
    return f"""Translate the report below into {target_language}.

Preserve the markdown structure (headings stay headings). Keep the
meaning faithful - this is a translation, not a rewrite.

Report:
{report}
"""


def reviewer_prompt(report: str) -> str:
    return f"""You are a senior reviewer giving human-style feedback on a
finished report, the way an editor-in-chief would comment before
publication.

Report:
{report}

Give 3-5 short, specific bullet points of feedback (e.g. "The Challenges
section is thin, add a concrete example", "Strong introduction"). Mix
praise with constructive notes. Keep each bullet under 20 words.
"""
