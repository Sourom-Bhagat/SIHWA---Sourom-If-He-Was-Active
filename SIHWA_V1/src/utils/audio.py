import streamlit as st
from google import genai
from google.genai import types
from src.llm.client import create_client


def transcribe_audio(audio_bytes, mime_type, api_key):
    """
    Transcribes audio input using Gemini and returns the text.
    Returns the transcribed string, or None on failure.
    """
    try:
        client = create_client(api_key)
        audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=mime_type)
        gen_cfg = types.GenerateContentConfig(temperature=0.0)
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=["Transcribe this audio exactly as spoken. Return only the raw text.", audio_part],
            config=gen_cfg,
        )
        return response.text.strip()
    except Exception as e:
        st.error(f"Failed to transcribe audio: {e}")
        return None
