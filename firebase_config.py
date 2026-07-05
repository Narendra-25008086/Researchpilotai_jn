"""
Firebase Admin SDK initialization for ResearchPilot AI.

NOTE: The Firebase *Web* SDK config (apiKey, authDomain, etc.) you get from
the Firebase console is meant for browser/JS apps. Streamlit runs on the
Python server side, so we connect using the **Firebase Admin SDK** instead,
authenticated with a service account key, not the web apiKey.

Credentials are loaded in this order:
1. st.secrets["firebase_service_account"]  (Streamlit Cloud - paste the
   service account JSON fields into your app's Settings -> Secrets, or
   into .streamlit/secrets.toml for local dev)
2. serviceAccountKey.json in the project root (local dev fallback, if you
   prefer a plain file instead of secrets.toml - keep it out of git)
"""

import json

import streamlit as st
import firebase_admin
from firebase_admin import credentials, firestore

# Your project ID, taken from the config you shared
FIREBASE_PROJECT_ID = "researchai-59e65"

# Local dev fallback path (used only if st.secrets has no service account)
SERVICE_ACCOUNT_PATH = "serviceAccountKey.json"


def _load_credentials():
    try:
        if "firebase_service_account" in st.secrets:
            sa_info = dict(st.secrets["firebase_service_account"])
            return credentials.Certificate(sa_info)
    except Exception:
        pass
    return credentials.Certificate(SERVICE_ACCOUNT_PATH)


@st.cache_resource
def init_firebase():
    """
    Initializes the Firebase Admin app exactly once (Streamlit re-runs the
    script on every interaction, so we cache this) and returns a Firestore
    client.
    """
    if not firebase_admin._apps:
        cred = _load_credentials()
        firebase_admin.initialize_app(cred, {
            "projectId": FIREBASE_PROJECT_ID,
        })

    return firestore.client()


def save_report(db, topic: str, notes: str, critique: str, final_report: str, **extra_fields):
    """Saves a completed research run to the 'reports' Firestore collection.

    extra_fields lets callers persist the newer agent outputs (fact_check,
    edited_report, citations, trend_analysis, code_snippet,
    translated_report, reviewer_feedback, revisions) without every old
    caller needing to know about them.
    """
    doc_ref = db.collection("reports").document()
    doc_ref.set({
        "topic": topic,
        "notes": notes,
        "critique": critique,
        "final_report": final_report,
        "created_at": firestore.SERVER_TIMESTAMP,
        **extra_fields,
    })
    return doc_ref.id


def get_recent_reports(db, limit: int = 10):
    """Fetches the most recent reports, newest first."""
    docs = (
        db.collection("reports")
        .order_by("created_at", direction=firestore.Query.DESCENDING)
        .limit(limit)
        .stream()
    )
    return [{**doc.to_dict(), "id": doc.id} for doc in docs]
