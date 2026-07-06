from datetime import datetime

import streamlit as st

from graph.workflow import run_workflow
from firebase_config import init_firebase, save_report, get_recent_reports
from login_ui import render_login
from pdf.report_generator import (
    generate_pdf,
    generate_docx,
    generate_excel,
    generate_csv,
    generate_png,
    get_shareable_image_link,
)
from agents.editor import editor_agent
from agents.reviewer import reviewer_agent
from agents.translation import translation_agent

def extract_context_from_attachments(uploaded_files, links_text):
    context = ""
    if uploaded_files:
        context += "\n\n--- Attached Files Context ---"
        for f in uploaded_files:
            name = f.name.lower()
            context += f"\n\n[File: {f.name}]"
            try:
                if name.endswith((".txt", ".md", ".json", ".csv", ".xml")):
                    content = f.read().decode("utf-8", errors="ignore")
                    context += f"\nContent:\n{content}"
                else:
                    context += f"\nReference attachment type: {f.type}"
            except Exception as e:
                context += f"\n[Error reading file content: {e}]"
    if links_text.strip():
        context += "\n\n--- Reference Web Links ---\n"
        context += links_text.strip()
    return context

# --------------------------------------------------
# About content (shown in the "About ResearchPilot AI" expander)
# --------------------------------------------------

ABOUT_RESEARCHPILOT_AI = """
# 🚀 About ResearchPilot AI
## 🌟 Overview
**ResearchPilot AI** is a next-generation **Multi-Agent Research & Report Generator** designed to transform how research is conducted, validated, and presented. It combines the power of multiple intelligent AI agents working together in real-time to produce **accurate, structured, and professional-quality reports** within minutes.
Unlike traditional tools, ResearchPilot AI simulates a **collaborative research team**, ensuring higher accuracy, better insights, and a seamless user experience.
---
## 🎯 Purpose
The primary goal of ResearchPilot AI is to:
* Simplify complex research workflows
* Reduce manual effort and time
* Deliver reliable and well-structured reports
* Provide real-time insights and analysis
It is built for:
* Students
* Researchers
* Professionals
* Content creators
* Analysts
---
## ⚙️ Key Features
### 🔍 Multi-Agent System
* Multiple AI agents collaborate in real-time
* Each agent performs a specific role for better efficiency
### ✔️ Fact-Checking & Validation
* Critic Agent verifies:
  * Accuracy
  * Sources
  * Logical consistency
* Reduces misinformation and hallucinations
### 📚 Citation & Sources
* Automatically includes:
  * Verified references
  * Source links
* Ensures credibility and trustworthiness
### 🔁 Iterative Improvement
* Continuous refinement loop:
  Research → Critic → Improve → Rewrite
* Produces high-quality outputs
### 🧠 Memory & Context Handling
* Tracks:
  * Previous steps
  * Key insights
  * Collected data
* Maintains consistency across the workflow
### ⚡ Real-Time Processing
* Live progress updates
* Step-by-step agent execution
* Fast report generation
### 📄 Multi-Format Export
* Download reports in:
  * PDF
  * Word
  * Excel
  * CSV
  * PNG
* Easy sharing and presentation
### ✍️ Editor Agent
* Enhances:
  * Grammar
  * Clarity
  * Tone
* Produces human-like polished content
### 💻 Code Agent (Optional)
* Generates:
  * Data analysis scripts
  * Python code
* Ideal for technical and analytical reports
### 🌍 Translation Agent
* Converts reports into multiple languages
* Expands global usability
### 🧑‍⚖️ Reviewer Agent
* Provides feedback like:
  * "Improve this section"
  * "Add examples"
* Ensures continuous quality improvement
### 📊 Timeline & Trend Analysis
* Analyzes:
  * Historical data
  * Future predictions
* Adds depth and insights to reports
---
## 🚀 Advantages
* ⏱️ Saves time and effort
* 🎯 High accuracy with validation
* 📊 Professional-quality output
* 🔄 Continuous improvement system
* 🌐 Supports multiple formats and languages
* 🤖 Simulates real research teams
---
## 💡 Uniqueness
What makes **ResearchPilot AI** stand out:
* Real-time multi-agent collaboration
* Built-in fact-checking system
* Iterative improvement workflow
* Advanced UI/UX with live processing feel
* End-to-end automation (Research → Report → Export)
---
## 👩‍💻 Our Team
### 🎨 Narendra Krishnan K S
**Frontend Developer**
* Designed and developed the interactive UI/UX
* Focused on real-time experience and responsiveness
### 🗄️ Juhi Jahan T S
**Database & Integration**
* Managed database connections and data flow
* Ensured seamless storage and retrieval
### ⚙️ Deepika
**Backend Developer**
* Built core system logic and multi-agent workflows
* Integrated APIs and processing pipelines
---
## 🌍 Vision
To build an intelligent ecosystem where AI agents collaborate seamlessly to deliver **fast, reliable, and insightful research solutions** for everyone.
---
## ✨ Conclusion
ResearchPilot AI is not just a tool — it is a **smart research companion** that brings together automation, intelligence, and innovation to redefine how reports are created.
"""

# --------------------------------------------------
# Page Config
# --------------------------------------------------

st.set_page_config(
    page_title="ResearchPilot AI",
    page_icon="🤖",
    layout="wide",
)

# --------------------------------------------------
# Firebase
# --------------------------------------------------

try:
    db = init_firebase()
    firebase_connected = True
except Exception as e:
    db = None
    firebase_connected = False
    firebase_error = str(e)

# --------------------------------------------------
# Load CSS
# --------------------------------------------------

with open("styles/style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# --------------------------------------------------
# Agent pipeline metadata (drives the live activity panel)
# --------------------------------------------------

AGENT_META = {
    "planner":     {"icon": "🧭", "name": "Planner Agent",     "activity": "Planning structure"},
    "researcher":  {"icon": "🔍", "name": "Research Agent",    "activity": "Collecting data"},
    "critic":      {"icon": "🧐", "name": "Critic Agent",      "activity": "Fact-checking (accuracy, sources, logic)"},
    "fact_check":  {"icon": "✅", "name": "Fact-Check",        "activity": "Scoring source reliability"},
    "writer":      {"icon": "✍️", "name": "Writer Agent",      "activity": "Generating report"},
    "editor":      {"icon": "🪄", "name": "Editor Agent",      "activity": "Improving grammar, clarity, tone"},
    "citation":    {"icon": "🔗", "name": "Citation Agent",    "activity": "Adding references & sources"},
    "trend":       {"icon": "📈", "name": "Trend Agent",       "activity": "Timeline & predictions"},
    "code_agent":  {"icon": "💻", "name": "Code Agent",        "activity": "Generating scripts"},
    "translation": {"icon": "🌍", "name": "Translation Agent", "activity": "Multi-language output"},
    "reviewer":    {"icon": "🗣️", "name": "Reviewer Agent",   "activity": "Human-like feedback"},
}

STATUS_LABEL = {"queued": "Queued", "active": "Active", "completed": "Completed", "error": "Error"}


def _build_grid_html(sequence, statuses, logs):
    cards = []
    for key in sequence:
        meta = AGENT_META[key]
        status = statuses.get(key, "queued")
        log_text = logs.get(key, "Waiting...")
        cards.append(
            f"""<div class="agent-card status-{status}">
                <div class="agent-head">
                    <span class="agent-name"><span class="status-dot"></span>{meta['icon']} {meta['name']}</span>
                    <span class="status-badge {status}">{STATUS_LABEL[status]}</span>
                </div>
                <div class="agent-log">{log_text}</div>
            </div>"""
        )
    return f'<div class="agent-grid">{"".join(cards)}</div>'


def _build_console_html(lines):
    rows = "".join(
        f'<div class="log-line"><span class="log-time">{t}</span>{msg}</div>'
        for t, msg in lines[-14:]
    )
    return f'<div class="console-panel">{rows}</div>'


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

with st.sidebar:

    st.markdown(
        '<div class="auth-logo-row" style="margin-bottom:14px;">'
        '<div class="auth-logo" style="width:34px;height:34px;font-size:13px;">AI</div>'
        '<div class="auth-brand" style="font-size:13px;">RESEARCH<span>PILOT</span> AI</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    if "user" in st.session_state:
        st.caption(f"Signed in as **{st.session_state.user['email']}**")
        if st.button("Log out"):
            try:
                import requests
                logout_url = "https://script.google.com/macros/s/AKfycbym2ADrLH9IdJakKAEyyJbqu3yGaFQ-Bren_6prgmUewGSXPJILaWTZVcszzL44Y1ww/exec"
                requests.post(logout_url, json={
                    "action": "logout",
                    "username": st.session_state.user["email"]
                }, timeout=5)
            except Exception as e:
                print(f"Error logging logout: {e}")
            del st.session_state["user"]
            st.rerun()

        st.markdown('<div class="divider-scan"></div>', unsafe_allow_html=True)
        with st.expander("🔑 Personal API Keys (Optional)", expanded=False):
            st.text_input("OpenAI API Key", type="password", key="custom_openai_key", help="Enter personal key to override system keys")
            st.text_input("Groq API Key", type="password", key="custom_groq_key")
            st.text_input("Gemini API Key", type="password", key="custom_gemini_key")
            st.text_input("Hugging Face API Key", type="password", key="custom_huggingface_key")
            st.text_input("OpenRouter API Key", type="password", key="custom_openrouter_key")
            st.text_input("Claude API Key", type="password", key="custom_claude_key")
            st.text_input("NewsAPI Key", type="password", key="custom_news_key")
            st.text_input("Alpha Vantage Key", type="password", key="custom_alpha_key")

    # -----------------------------
    # API Status List
    # -----------------------------
    st.markdown('<div class="divider-scan"></div>', unsafe_allow_html=True)
    st.subheader("🔌 Connected APIs")

    from utils.helper import get_env

    for label, env_key in [
        ("OpenAI", "OPENAI_API_KEY"),
        ("Groq", "GROQ_API_KEY"),
        ("Gemini", "GEMINI_API_KEY"),
        ("Hugging Face", "HUGGINGFACE_API_KEY"),
        ("OpenRouter", "OPENROUTER_API_KEY"),
        ("Claude", "PLATFORM_CLAUDE_API_KEY"),
        ("LangSmith", "LANGSMITH_API_KEY"),
        ("NVIDIA", "NVIDIA_API_KEY"),
        ("NewsAPI", "NEWS_API_KEY"),
        ("Alpha Vantage", "ALPHA_VANTAGE_API_KEY"),
        ("ImgBB", "IMGBB_API_KEY"),
    ]:
        try:
            get_env(env_key)
            st.success(f"🟢 {label} Connected")
        except ValueError:
            st.error(f"🔴 {label} Not Connected")

    if firebase_connected:
        st.success("🟢 Firebase Connected")
    else:
        st.error("🔴 Firebase Not Connected")
        with st.expander("Firebase Details"):
            st.caption(firebase_error)

    # Google Sheets Apps Script connection status
   

    st.markdown('<div class="divider-scan"></div>', unsafe_allow_html=True)
    st.info("Supervisor-Based Multi-Agent Architecture")

    # -----------------------------
    # Memory & History (Logged-in only)
    # -----------------------------
    if "user" in st.session_state:
        st.markdown('<div class="divider-scan"></div>', unsafe_allow_html=True)
        st.subheader("🧠 Memory Panel")

        memory_log = st.session_state.setdefault("memory_log", [])
        if not memory_log:
            st.caption("No context collected yet this session.")
        else:
            st.markdown(
                f'<div class="memory-card"><div class="memory-label">Runs this session</div>'
                f'<div class="memory-value">{len(memory_log)}</div></div>',
                unsafe_allow_html=True,
            )
            for entry in reversed(memory_log[-5:]):
                st.markdown(
                    f'<div class="memory-card">'
                    f'<div class="memory-label">{entry["time"]} · {entry["topic"][:40]}</div>'
                    f'<div class="memory-value">{entry["insight"]}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        st.markdown('<div class="divider-scan"></div>', unsafe_allow_html=True)
        st.subheader("📜 Recent Reports")

        if firebase_connected:
            try:
                recent = get_recent_reports(db, limit=10)
                if not recent:
                    st.caption("No reports saved yet.")
                else:
                    for r in recent:
                        with st.expander(r.get("topic", "Untitled")):
                            st.markdown(r.get("final_report", ""))
            except Exception as e:
                st.caption(f"Couldn't load history: {e}")
        else:
            st.caption("Connect Firebase to see saved report history.")

# --------------------------------------------------
# Auth gate — stop here until the user is logged in
# --------------------------------------------------

if "user" not in st.session_state:
    render_login()
    st.stop()

# Reset background image to default main dashboard styles (overriding login console robot background)
main_bg_style = """
<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background-image:
        radial-gradient(circle at 10% 10%, rgba(59, 130, 246, 0.15), transparent 45%),
        radial-gradient(circle at 90% 15%, rgba(139, 92, 246, 0.14), transparent 45%),
        radial-gradient(circle at 50% 100%, rgba(34, 211, 238, 0.08), transparent 45%) !important;
    background-attachment: fixed !important;
    min-height: 100vh !important;
}
</style>
"""
st.markdown(main_bg_style, unsafe_allow_html=True)

# --------------------------------------------------
# Header
# --------------------------------------------------

st.markdown(
    """
<div class='hero-shell'>
  <div class='main-title'>RESEARCHPILOT AI</div>
  <div class='sub-title'>Live Multi-Agent Research & Report Generator</div>
  <div class='research-pill-row'>
    <span class='research-pill'><span class='pulse-dot'></span>Research pipeline active</span>
    <span class='research-pill'>⚡ Multi-agent validation</span>
  </div>
</div>
""",
    unsafe_allow_html=True,
)

with st.expander("ℹ️ About RESEARCHPILOT AI", expanded=False):
    st.markdown(ABOUT_RESEARCHPILOT_AI)

# --------------------------------------------------
# Run options
# --------------------------------------------------

with st.expander("⚙️ Run options", expanded=False):
    col_a, col_b = st.columns(2)
    with col_a:
        enable_code = st.checkbox("💻 Enable Code Agent (generate analysis scripts)", key="main_enable_code")
    with col_b:
        enable_translation = st.checkbox("🌍 Enable Translation Agent", key="main_enable_translation")
    target_language = "English"
    if enable_translation:
        target_language = st.selectbox(
            "Translate final report into",
            ["Hindi", "Tamil", "Spanish", "French", "German", "Japanese", "Arabic"],
            key="main_target_language"
        )

# --------------------------------------------------
# Idle agent grid preview (before a run starts)
# --------------------------------------------------

if "last_result" not in st.session_state:
    idle_sequence = ["planner", "researcher", "critic", "fact_check", "writer", "editor", "citation", "reviewer"]
    st.markdown(
        _build_grid_html(idle_sequence, {k: "queued" for k in idle_sequence}, {}),
        unsafe_allow_html=True,
    )

st.write("")

# --------------------------------------------------
# Topic Input
# --------------------------------------------------

col_badge, col_input = st.columns([0.06, 0.94], vertical_alignment="center")
with col_badge:
    st.markdown('<div class="ai-input-badge">🤖 AI</div>', unsafe_allow_html=True)
with col_input:
    topic = st.text_input(
        "Ask ResearchPilot AI",
        placeholder="Example: AI Adoption in Indian Insurance Sector 2026",
        label_visibility="collapsed",
    )

# HTML/JS Listener for Clipboard Screenshot Paste & PrintScreen key detection
st.markdown(
    """
    <script>
    const parentDoc = window.parent.document;
    if (!parentDoc._screenshot_paste_listener_added) {
        parentDoc._screenshot_paste_listener_added = true;
        parentDoc.addEventListener('paste', (e) => {
            const items = (e.clipboardData || e.originalEvent.clipboardData).items;
            for (let item of items) {
                if (item.type.indexOf('image/') === 0) {
                    alert("📸 Screenshot paste detected! Please upload the saved screenshot image using the drag-and-drop box below.");
                }
            }
        });
        parentDoc.addEventListener('keyup', (e) => {
            if (e.key === 'PrintScreen') {
                alert("📸 Screenshot taken! You can paste (Ctrl+V) it in the attachment section.");
            }
        });
    }
    </script>
    """,
    unsafe_allow_html=True,
)

# Responsive Drag-and-Drop Uploader
with st.expander("📎 Attach Context Files, Images, Videos or Links (Drag & Drop)", expanded=False):
    uploaded_files = st.file_uploader(
        "Drag and drop files here (TXT, MD, PDF, CSV, JSON, PNG, JPG, MP4)",
        accept_multiple_files=True,
        type=["txt", "md", "pdf", "csv", "json", "png", "jpg", "jpeg", "mp4"]
    )
    links_input = st.text_area(
        "Reference Links (one per line)",
        placeholder="https://example.com/source-article"
    )

# --------------------------------------------------
# Generate Report (runs the pipeline, then saves everything
# into session_state so it survives later reruns caused by
# other buttons like "Translate now" or "Run another polish
# pass" -- those used to wipe the whole report because this
# block's "if st.button(...)" turns False again on any later
# rerun, and the report was only ever rendered inside it.
# --------------------------------------------------

if st.button("🚀 Generate Report"):

    if topic.strip() == "":
        st.warning("Please enter a research topic.")

    else:
        # Construct context from file uploads and links
        full_topic = topic
        context_str = extract_context_from_attachments(uploaded_files, links_input)
        if context_str:
            full_topic += context_str

        sequence = ["planner", "researcher", "critic", "fact_check", "writer", "editor", "citation", "trend"]
        if enable_code:
            sequence.append("code_agent")
        if enable_translation:
            sequence.append("translation")
        sequence.append("reviewer")

        statuses = {k: "queued" for k in sequence}
        logs = {}
        console_lines = []
        iteration_count = 0

        grid_placeholder = st.empty()
        console_placeholder = st.empty()
        iteration_placeholder = st.empty()

        def _log(msg):
            console_lines.append((datetime.now().strftime("%H:%M:%S"), msg))
            console_placeholder.markdown(_build_console_html(console_lines), unsafe_allow_html=True)

        def _refresh():
            grid_placeholder.markdown(_build_grid_html(sequence, statuses, logs), unsafe_allow_html=True)

        statuses[sequence[0]] = "active"
        logs[sequence[0]] = "Streaming results..."
        _refresh()
        _log("Initializing system...")
        _log("Loading agents...")
        _log(f"Options -> Code Agent: {enable_code} | Translation: {enable_translation} ({target_language})")

        def _progress_callback(node_name):
            global iteration_count
            ts_label = AGENT_META.get(node_name, {}).get("name", node_name)

            if node_name == "bump_revisions":
                iteration_count += 1
                statuses["researcher"] = "active"
                logs["researcher"] = "Re-researching after critic feedback..."
                for k in ("critic", "fact_check"):
                    if k in statuses:
                        statuses[k] = "queued"
                        logs[k] = "Waiting..."
                _log(f"↻ Supervisor sent research back for revision (iteration {iteration_count})")
                iteration_placeholder.markdown(
                    f'<span class="iteration-chip"><span class="spin-icon">↻</span> Iteration {iteration_count}</span>',
                    unsafe_allow_html=True,
                )
                _refresh()
                return

            if node_name in statuses:
                statuses[node_name] = "completed"
                logs[node_name] = "Completed ✔"
                _log(f"✅ {ts_label} completed")

                idx = sequence.index(node_name) if node_name in sequence else -1
                if 0 <= idx < len(sequence) - 1:
                    nxt = sequence[idx + 1]
                    statuses[nxt] = "active"
                    logs[nxt] = "Streaming results..."
                _refresh()

        result = run_workflow(
            full_topic,
            enable_code=enable_code,
            enable_translation=enable_translation,
            target_language=target_language,
            progress_callback=_progress_callback,
        )

        _log("Report generation complete.")

        # Persist everything needed for display + export.
        st.session_state.last_result = result
        st.session_state.last_topic = topic
        st.session_state.last_target_language = target_language
        st.session_state.pop("on_demand_translation", None)
        st.session_state.pop("on_demand_translation_lang", None)

        notes = result["notes"]
        critique = result["critique"]
        fact_check_verdict = result.get("fact_check", "WEAK")
        final_report = result.get("edited_report") or result["final_report"]
        citations = result.get("citations", "")
        trend_analysis = result.get("trend_analysis", "")
        code_snippet = result.get("code_snippet", "")
        translated_report = result.get("translated_report", "")
        reviewer_feedback = result.get("reviewer_feedback", "")
        revisions = result.get("revisions", 0)

        # -----------------------------
        # Save to Firebase + Memory Panel
        # -----------------------------
        if firebase_connected:
            try:
                save_report(
                    db, topic, notes, critique, final_report,
                    fact_check=fact_check_verdict,
                    citations=citations,
                    trend_analysis=trend_analysis,
                    code_snippet=code_snippet,
                    translated_report=translated_report,
                    reviewer_feedback=reviewer_feedback,
                    revisions=revisions,
                )
                st.toast("Saved to Firebase ✅")
            except Exception as e:
                st.warning(f"Report generated, but saving to Firebase failed: {e}")
        else:
            st.info("Firebase isn't connected, so this report wasn't saved to history.")

        st.session_state.memory_log.append({
            "time": datetime.now().strftime("%H:%M"),
            "topic": topic,
            "insight": (final_report[:140] + "…") if len(final_report) > 140 else final_report,
        })

        st.rerun()

# --------------------------------------------------
# Report display (reads from session_state so it survives
# reruns triggered by "Translate now", "Run another polish
# pass", or any other widget on the page)
# --------------------------------------------------

if st.session_state.get("last_result"):
    result = st.session_state.last_result
    display_target_language = st.session_state.get("last_target_language", "English")

    notes = result.get("notes", "")
    critique = result.get("critique", "")
    fact_check_verdict = result.get("fact_check", "WEAK")
    final_report = result.get("edited_report") or result.get("final_report", "")
    citations = result.get("citations", "")
    trend_analysis = result.get("trend_analysis", "")
    code_snippet = result.get("code_snippet", "")
    translated_report = result.get("translated_report", "")
    reviewer_feedback = result.get("reviewer_feedback", "")
    revisions = result.get("revisions", 0)

    if revisions > 0:
        st.markdown(
            f'<span class="iteration-chip improved">↻ Iteration {revisions} applied · '
            f'Supervisor sent research back once before approving it</span>',
            unsafe_allow_html=True,
        )

    badge_class = {"VERIFIED": "verified", "WEAK": "weak", "CONFLICT": "conflict"}.get(fact_check_verdict, "weak")
    badge_icon = {"VERIFIED": "✔", "WEAK": "⚠", "CONFLICT": "✖"}.get(fact_check_verdict, "⚠")
    st.markdown(
        f'<span class="verify-badge {badge_class}">{badge_icon} {fact_check_verdict.title()} Source Review</span>',
        unsafe_allow_html=True,
    )

    st.write("")
    st.success("✅ Report Generated")

    with st.expander("📚 Research Notes", expanded=False):
        st.markdown(notes)

    with st.expander("🧐 Critique", expanded=False):
        st.markdown(critique)

    with st.expander("📄 Final Report", expanded=True):
        st.markdown(final_report)

    with st.expander("🔗 Citations & Sources", expanded=True):
        st.markdown(citations)

    with st.expander("📈 Timeline & Trend Analysis", expanded=False):
        st.markdown(trend_analysis)

    if code_snippet:
        with st.expander("💻 Generated Code", expanded=False):
            st.code(code_snippet, language="python")

    if translated_report:
        with st.expander(f"🌍 Translated Report ({display_target_language})", expanded=False):
            st.markdown(translated_report)

    with st.expander("🗣️ Reviewer Feedback", expanded=True):
        st.markdown(reviewer_feedback)

    if st.session_state.get("on_demand_translation"):
        with st.expander(f"🌍 Report in {st.session_state.get('on_demand_translation_lang', '')}", expanded=True):
            st.markdown(st.session_state.on_demand_translation)

    # -----------------------------
    # Sections used for export
    # -----------------------------
    sections = [
        ("Final Report", final_report),
        ("Citations & Sources", citations),
        ("Timeline & Trend Analysis", trend_analysis),
    ]
    if code_snippet:
        sections.append(("Generated Code", code_snippet))
    if translated_report:
        sections.append((f"Translated Report ({display_target_language})", translated_report))
    if st.session_state.get("on_demand_translation"):
        sections.append((
            f"Report in {st.session_state.get('on_demand_translation_lang', '')}",
            st.session_state.on_demand_translation,
        ))
    sections += [
        ("Reviewer Feedback", reviewer_feedback),
        ("Research Notes", notes),
        ("Critique", critique),
    ]
    st.session_state.last_sections = sections

    # -----------------------------
    # Interactive follow-ups
    # -----------------------------
    st.markdown('<div class="divider-scan"></div>', unsafe_allow_html=True)
    st.subheader("💬 Refine this run?")

    col_r1, col_r2 = st.columns(2)

    with col_r1:
        if st.button("🔁 Run another polish pass"):
            with st.spinner("Editor + Reviewer are refining the report..."):
                refined = editor_agent(final_report)
                refined_feedback = reviewer_agent(refined)
            st.session_state.last_result["edited_report"] = refined
            st.session_state.last_result["reviewer_feedback"] = refined_feedback
            st.success("Refined — the Final Report above is now updated.")
            st.rerun()

    with col_r2:
        translate_lang = st.selectbox(
            "Translate report into",
            ["Hindi", "Tamil", "Spanish", "French", "German", "Japanese", "Arabic"],
            key="ondemand_translate_lang",
        )
        if st.button("🌐 Translate now"):
            with st.spinner(f"Translation Agent is converting to {translate_lang}..."):
                on_demand_translation = translation_agent(final_report, translate_lang)
            st.session_state.on_demand_translation = on_demand_translation
            st.session_state.on_demand_translation_lang = translate_lang
            st.rerun()


# --------------------------------------------------
# Export options (uses the most recent run's sections)
# --------------------------------------------------

if st.session_state.get("last_sections"):
    st.markdown('<div class="divider-scan"></div>', unsafe_allow_html=True)
    st.subheader("📤 Export")

    export_topic = topic.strip() or "report"
    file_stub = export_topic[:40].strip().replace(" ", "_") or "report"
    sections = st.session_state.last_sections

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        try:
            st.download_button(
                "⬇️ PDF", data=generate_pdf(export_topic, sections),
                file_name=f"{file_stub}_report.pdf", mime="application/pdf",
                use_container_width=True,
            )
        except Exception as e:
            st.warning(f"PDF failed: {e}")

    with col2:
        try:
            st.download_button(
                "⬇️ Word", data=generate_docx(export_topic, sections),
                file_name=f"{file_stub}_report.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        except Exception as e:
            st.warning(f"Word failed: {e}")

    with col3:
        try:
            st.download_button(
                "⬇️ Excel", data=generate_excel(export_topic, sections),
                file_name=f"{file_stub}_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        except Exception as e:
            st.warning(f"Excel failed: {e}")

    with col4:
        try:
            st.download_button(
                "⬇️ CSV", data=generate_csv(export_topic, sections),
                file_name=f"{file_stub}_report.csv", mime="text/csv",
                use_container_width=True,
            )
        except Exception as e:
            st.warning(f"CSV failed: {e}")

    with col5:
        try:
            st.download_button(
                "⬇️ PNG", data=generate_png(export_topic, sections),
                file_name=f"{file_stub}_report.png", mime="image/png",
                use_container_width=True,
            )
        except Exception as e:
            st.warning(f"PNG failed: {e}")

    if st.button("🔗 Get shareable image link (ImgBB)"):
        try:
            with st.spinner("Uploading to ImgBB..."):
                url = get_shareable_image_link(export_topic, sections)
            st.success("Link ready:")
            st.code(url)
        except Exception as e:
            st.warning(f"Couldn't get a shareable link: {e}")