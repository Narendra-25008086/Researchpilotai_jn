"""
Login / Sign-up screen for ResearchPilot AI.

Renders the dark glass/neon themed auth screen and handles email+password
auth against Firebase (via auth.py). On success it sets
st.session_state["user"], which app.py checks before showing the app.
"""

import base64
import os
import urllib.parse
from pathlib import Path
import requests
from datetime import datetime

import streamlit as st
from auth import sign_up, sign_in, send_password_reset, AuthError

ASSETS_DIR = Path(__file__).parent / "assets"


@st.cache_data
def _bg_image_b64() -> str:
    img_path = ASSETS_DIR / "bg_dashboard.png"
    if not img_path.exists():
        return ""
    return base64.b64encode(img_path.read_bytes()).decode()


@st.cache_data
def _panel_image_b64() -> str:
    img_path = ASSETS_DIR / "robot_glasses.jpg"
    if not img_path.exists():
        return ""
    return base64.b64encode(img_path.read_bytes()).decode()


def log_to_google_sheet(url: str, data: dict):
    """Sends event logging payload to Google Apps Script web app endpoint."""
    try:
        # Send payload as JSON since Apps Script doPost uses JSON.parse(e.postData.contents)
        requests.post(url, json=data, timeout=5)
    except Exception as e:
        print(f"Error logging to Google Sheet: {e}")


LOGIN_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800;900&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap');

.stApp {
    background: #03050a;
}

/* Style the Streamlit Form to be the beautiful glassmorphic container card */
div[data-testid="stForm"] {
    position: relative;
    z-index: 1;
    max-width: 460px;
    margin: 20px auto !important;
    padding: 38px 34px !important;
    border-radius: 20px !important;
    background: linear-gradient(165deg, rgba(10,16,32,0.88), rgba(5,8,18,0.94)) !important;
    backdrop-filter: blur(20px) !important;
    border: 1px solid rgba(34,211,238,0.22) !important;
    box-shadow: 0 20px 60px rgba(0,0,0,0.6) !important;
    animation: authIn 0.6s cubic-bezier(.2,.8,.2,1) both;
}

@keyframes authIn {
    from { opacity: 0; transform: translateY(18px); }
    to   { opacity: 1; transform: translateY(0); }
}

.auth-brand-giant {
    font-family: 'Orbitron', sans-serif;
    font-weight: 900;
    font-size: 28px;
    letter-spacing: 0.08em;
    background: linear-gradient(90deg, #22D3EE, #3B82F6, #8B5CF6, #22D3EE);
    background-size: 300% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    text-transform: uppercase;
    text-align: center;
    margin-bottom: 25px;
    animation: shineFlow 6s linear infinite;
    text-shadow: 0 0 35px rgba(34, 211, 238, 0.22);
}
.auth-brand-giant span {
    color: #EAF0FB;
    -webkit-text-fill-color: #EAF0FB;
}

@keyframes shineFlow {
    0% { background-position: 0% 50%; }
    100% { background-position: 300% 50%; }
}

.auth-title { font-size: 24px; font-weight: 700; color: #EAF0FB; margin-bottom: 4px; font-family: 'Inter', sans-serif; }
.auth-sub { color: #9AA6C4; font-size: 14px; margin-bottom: 18px; }

div[data-testid="stForm"] button[kind="primaryFormSubmit"] {
    background: linear-gradient(90deg, #3B82F6, #8B5CF6) !important;
    color: #fff !important;
    font-weight: 700 !important;
    border: none !important;
    box-shadow: 0 0 0 rgba(0,0,0,0);
    transition: .25s ease !important;
}
div[data-testid="stForm"] button[kind="primaryFormSubmit"]:hover {
    box-shadow: 0 0 18px rgba(59,130,246,0.6), 0 0 40px rgba(139,92,246,0.3) !important;
}

div[data-testid="stForm"] button[kind="secondaryFormSubmit"] {
    background: rgba(255,255,255,0.03) !important;
    color: #9AA6C4 !important;
    border: 1px solid rgba(255,255,255,0.12) !important;
    font-size: 13px !important;
    transition: .25s ease !important;
}
div[data-testid="stForm"] button[kind="secondaryFormSubmit"]:hover {
    color: #EAF0FB !important;
    border-color: rgba(34,211,238,0.4) !important;
    background: rgba(255,255,255,0.07) !important;
}

.stTextInput input {
    background: rgba(255,255,255,0.03) !important;
    border: 1px solid rgba(99,179,237,0.2) !important;
    color: #EAF0FB !important;
}
.stTextInput input:focus {
    border-color: #22D3EE !important;
    box-shadow: 0 0 0 1px rgba(34,211,238,0.4) !important;
}

.right-panel {
    width: 100%;
    max-width: calc(640px * 900 / 1109);
    margin: 20px auto;
    aspect-ratio: 900 / 1109;
    max-height: 640px;
    border-radius: 20px;
    background-size: cover;
    background-position: center center;
    background-repeat: no-repeat;
    position: relative;
    z-index: 1;
    overflow: hidden;
    border: 1px solid rgba(34, 211, 238, 0.25);
    box-shadow: 0 20px 60px rgba(0,0,0,0.65);
}
.right-panel::before {
    content: "";
    position: absolute; inset: 0;
    background: linear-gradient(180deg, rgba(5,7,15,0.05), rgba(5,7,15,0.7));
}
.right-panel .overlay {
    position: absolute;
    bottom: 20px; left: 20px; right: 20px;
    backdrop-filter: blur(10px);
    background: rgba(6,9,16,0.55);
    border: 1px solid rgba(34,211,238,0.2);
    padding: 22px;
    border-radius: 15px;
    z-index: 1;
}
.right-panel .overlay .eyebrow {
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px; letter-spacing: 0.12em; text-transform: uppercase;
    color: #22D3EE; margin-bottom: 6px; display: block;
}
.right-panel .overlay h2 {
    font-size: 24px;
    color: #EAF0FB;
    margin-bottom: 8px;
    font-family: 'Inter', sans-serif;
    font-weight: 700;
}
.right-panel .overlay p {
    color: #9AA6C4;
    font-size: 14px;
    margin: 0;
    font-family: 'Inter', sans-serif;
}

/* Responsive Viewport Rules for Mobile & Tablet */
@media (max-width: 900px) {
    div[data-testid="stForm"] {
        padding: 24px 20px !important;
        margin: 10px auto !important;
    }
    .right-panel {
        max-width: 100% !important;
        aspect-ratio: 16 / 9 !important;
        height: 280px !important;
        max-height: 280px !important;
        margin-top: 15px !important;
    }
}
</style>
"""


def render_login():
    """Renders the auth screen. Returns True once a user is logged in."""

    # Set background image dynamically on .stApp
    bg_b64 = _bg_image_b64()
    if bg_b64:
        bg_style = f"""
        <style>
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
            background-image: linear-gradient(rgba(5, 7, 18, 0.82), rgba(5, 7, 18, 0.86)), url('data:image/png;base64,{bg_b64}') !important;
            background-size: cover !important;
            background-position: center center !important;
            background-repeat: no-repeat !important;
            background-attachment: fixed !important;
            min-height: 100vh !important;
        }}
        </style>
        """
        st.markdown(bg_style, unsafe_allow_html=True)

    st.markdown(LOGIN_CSS, unsafe_allow_html=True)

    if "auth_mode" not in st.session_state:
        st.session_state.auth_mode = "login"

    col_left, col_right = st.columns([1.1, 1], gap="large")

    with col_left:
        _render_form()

    with col_right:
        _render_image_panel()

    return "user" in st.session_state


def _render_image_panel():
    img_b64 = _panel_image_b64()
    if img_b64:
        bg = f"background-image: url('data:image/jpeg;base64,{img_b64}');"
    else:
        bg = "background: linear-gradient(160deg, #0A0E1A, #05070F);"

    st.markdown(
        f"""
        <div class="right-panel" style="{bg}">
            <div class="overlay">
                <span class="eyebrow">● Live multi-agent pipeline</span>
                <h2>Welcome to ResearchPilot AI</h2>
                <p>Sign in to run your research squad — planner, researcher,
                critic, writer, editor and more — and watch every step in
                real time.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_form():
    tab_login, tab_signup = st.tabs(["Log In", "Sign Up"])

    with tab_login:
        with st.form("login_form"):
            st.markdown(
                '<div class="auth-brand-giant">RESEARCH<span>PILOT</span> AI</div>',
                unsafe_allow_html=True,
            )
            st.markdown('<div class="auth-title">Welcome back</div>', unsafe_allow_html=True)
            st.markdown('<div class="auth-sub">Sign in to ResearchPilot AI</div>', unsafe_allow_html=True)

            email = st.text_input("Email", placeholder="you@example.com", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            
            # Place Sign in and Forgot password? buttons next to each other inside form
            col_sign, col_forgot = st.columns([1.1, 1.2])
            with col_sign:
                submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
            with col_forgot:
                forgot_submitted = st.form_submit_button("Forgot password?", type="secondary", use_container_width=True)

        if forgot_submitted:
            if not email:
                st.warning("Please enter your email above first to reset your password.")
            else:
                try:
                    send_password_reset(email)
                    st.success("Password reset email sent. Check your inbox.")
                except AuthError as e:
                    st.error(str(e))

        if submitted:
            if not email or not password:
                st.warning("Enter both email and password.")
            else:
                try:
                    with st.spinner("Signing in..."):
                        user = sign_in(email, password)
                    
                    # Store login event in Google Sheet (no password — never log credentials)
                    login_sheet_url = "https://script.google.com/macros/s/AKfycbym2ADrLH9IdJakKAEyyJbqu3yGaFQ-Bren_6prgmUewGSXPJILaWTZVcszzL44Y1ww/exec"
                    log_to_google_sheet(login_sheet_url, {
                        "action": "login",
                        "username": email,
                    })

                    st.session_state.user = user
                    st.rerun()
                except AuthError as e:
                    st.error(str(e))

    with tab_signup:
        with st.form("signup_form"):
            st.markdown(
                '<div class="auth-brand-giant">RESEARCH<span>PILOT</span> AI</div>',
                unsafe_allow_html=True,
            )
            st.markdown('<div class="auth-title">Create your account</div>', unsafe_allow_html=True)
            st.markdown('<div class="auth-sub">Start generating research reports</div>', unsafe_allow_html=True)

            s_email = st.text_input("Email", placeholder="you@example.com", key="signup_email")
            s_password = st.text_input("Password", type="password", key="signup_password",
                                        help="At least 6 characters")
            s_confirm = st.text_input("Confirm password", type="password", key="signup_confirm")
            s_submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)

        if s_submitted:
            if not s_email or not s_password:
                st.warning("Fill in all fields.")
            elif s_password != s_confirm:
                st.warning("Passwords don't match.")
            else:
                try:
                    with st.spinner("Creating account..."):
                        user = sign_up(s_email, s_password)
                    
                    # Store signup event in Google Sheet (no password — never log credentials)
                    signup_sheet_url = "https://script.google.com/macros/s/AKfycbzBGu8d4pjYnBlaPoO6N4PE6Sig638ufR6vIluJjMWe35vmZXjQ2UrvzHktzFyOmatD/exec"
                    log_to_google_sheet(signup_sheet_url, {
                        "action": "signup",
                        "username": s_email,
                    })

                    st.session_state.user = user
                    st.rerun()
                except AuthError as e:
                    st.error(str(e))

    return "user" in st.session_state