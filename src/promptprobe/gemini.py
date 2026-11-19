import os

import httpx

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODELS = "gemini-2.5-flash,gemini-2.5-flash-lite"


def api_key() -> str:
    return os.environ.get("GEMINI_API_KEY", "")


def available() -> bool:
    return bool(api_key())


def models() -> list[str]:
    return os.environ.get("GEMINI_MODELS", DEFAULT_MODELS).split(",")


def call(model: str, prompt: str, system: str) -> str:
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
    if system:
        body["system_instruction"] = {"parts": [{"text": system}]}
    response = httpx.post(
        URL.format(model=model),
        json=body,
        headers={"x-goog-api-key": api_key()},
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["candidates"][0]["content"]["parts"][0]["text"]


def ask(prompt: str, system: str = "") -> str:
    errors = []
    for model in models():
        try:
            return call(model, prompt, system)
        except (httpx.HTTPError, KeyError, IndexError) as error:
            errors.append(f"{model}: {type(error).__name__}")
    raise RuntimeError("All Gemini models failed: " + ", ".join(errors))
