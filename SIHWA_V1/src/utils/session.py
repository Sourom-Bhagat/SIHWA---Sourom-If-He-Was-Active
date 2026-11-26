import os
import json
import streamlit as st
from src.config import LOG_PATH


def save_history(history):
    """Persists the full chat history list to disk (keeps last 50 turns)."""
    with open(LOG_PATH, 'w') as f:
        json.dump(history[-50:], f, indent=2)


def load_history():
    """Loads chat history from disk."""
    if os.path.exists(LOG_PATH):
        try:
            with open(LOG_PATH) as f:
                return json.load(f)
        except Exception:
            return []
    return []


def clear_history():
    """Resets all session state and removes the log file."""
    st.session_state.chat_history = []
    st.session_state.text_context_input = ""
    if os.path.exists(LOG_PATH):
        os.remove(LOG_PATH)
    if "latest_results" in st.session_state:
        del st.session_state.latest_results


def init_session_state():
    """Initializes all required session state keys with defaults.
    Starts with empty chat_history in memory unless saved history is explicitly loaded."""
    defaults = {
        "chat_history": [],
        "current_persona": "general",
        "text_context_input": "",
        "audio_key": 0,
        "trigger_run": False,
        "is_running": False,
        "last_run_time": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
