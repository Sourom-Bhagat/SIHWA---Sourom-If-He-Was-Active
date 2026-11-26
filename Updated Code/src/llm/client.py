from google import genai
from google.genai import types


def create_client(api_key):
    """Creates a Gemini API client instance."""
    return genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})


def call_gemini_json(client, prompt, temperature=0.0):
    """Calls Gemini with JSON response mode and returns parsed text."""
    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        temperature=temperature,
    )
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=config,
    )
    return response.text
