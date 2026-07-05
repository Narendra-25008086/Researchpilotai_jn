"""
Firebase Authentication (REST API) for ResearchPilot AI.

This is separate from firebase_config.py, which uses the Admin SDK for
Firestore. User sign-in/sign-up needs the *client* Identity Toolkit REST
API, which is authenticated with the Firebase **Web API key** (the
`apiKey` field from the Firebase console web config) - not the service
account JSON.

The web API key is read from the environment (FIREBASE_API_KEY), never
hardcoded here.
"""

import requests
from utils.helper import get_env

IDENTITY_TOOLKIT_URL = "https://identitytoolkit.googleapis.com/v1/accounts"


def _call(endpoint: str, payload: dict) -> dict:
    api_key = get_env("FIREBASE_API_KEY")
    url = f"{IDENTITY_TOOLKIT_URL}:{endpoint}?key={api_key}"
    resp = requests.post(url, json=payload, timeout=15)
    data = resp.json()
    if resp.status_code != 200:
        message = data.get("error", {}).get("message", "AUTH_ERROR")
        raise AuthError(_friendly_message(message))
    return data


class AuthError(Exception):
    pass


def _friendly_message(code: str) -> str:
    mapping = {
        "EMAIL_EXISTS": "An account with this email already exists.",
        "EMAIL_NOT_FOUND": "No account found with this email.",
        "INVALID_PASSWORD": "Incorrect password.",
        "INVALID_LOGIN_CREDENTIALS": "Incorrect email or password.",
        "USER_DISABLED": "This account has been disabled.",
        "WEAK_PASSWORD : Password should be at least 6 characters": "Password must be at least 6 characters.",
        "MISSING_PASSWORD": "Please enter a password.",
        "INVALID_EMAIL": "Please enter a valid email address.",
    }
    for key, friendly in mapping.items():
        if code.startswith(key.split(" ")[0]):
            return friendly
    return code.replace("_", " ").title()


def sign_up(email: str, password: str) -> dict:
    """Creates a new Firebase user account. Returns the user's idToken/email."""
    data = _call("signUp", {
        "email": email,
        "password": password,
        "returnSecureToken": True,
    })
    return {"email": data["email"], "idToken": data["idToken"], "localId": data["localId"]}


def sign_in(email: str, password: str) -> dict:
    """Signs in an existing Firebase user. Returns the user's idToken/email."""
    data = _call("signInWithPassword", {
        "email": email,
        "password": password,
        "returnSecureToken": True,
    })
    return {"email": data["email"], "idToken": data["idToken"], "localId": data["localId"]}


def send_password_reset(email: str) -> None:
    _call("sendOobCode", {"requestType": "PASSWORD_RESET", "email": email})
