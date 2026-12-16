import json
import os
import re
import sys
import time
from typing import Any, Dict
from google import genai
from config import GEMINI_API_KEY, DEFAULT_GEMINI_MODEL, FALLBACK_GEMINI_MODELS

# Ensure UTF-8 output
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

_client = None


def get_client() -> genai.Client:
    global _client
    if _client is None:
        api_key = GEMINI_API_KEY or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is missing. Please set it in your .env file.")
        _client = genai.Client(api_key=api_key)
    return _client


def _extract_response_text(response: Any) -> str:
    """Safely extract text from a Google GenAI Interactions response."""
    output = getattr(response, "output_text", None)
    if isinstance(output, str) and output.strip():
        return output.strip()

    outputs = getattr(response, "outputs", None)
    if outputs:
        parts = []
        for item in outputs:
            txt = getattr(item, "text", None)
            if isinstance(txt, str) and txt.strip():
                parts.append(txt.strip())
        if parts:
            return "\n".join(parts)

    text_attr = getattr(response, "text", None)
    if isinstance(text_attr, str) and text_attr.strip():
        return text_attr.strip()

    raise ValueError("Empty text response received from Gemini API.")


def call_gemini(prompt: str, model: str = DEFAULT_GEMINI_MODEL, max_retries: int = 2) -> str:
    """Call Google GenAI Interactions API with exponential backoff and model fallback."""
    client = get_client()
    models_to_try = [model] + [m for m in FALLBACK_GEMINI_MODELS if m != model]

    last_error = None
    for m in models_to_try:
        for attempt in range(max_retries + 1):
            try:
                response = client.interactions.create(
                    model=m,
                    input=prompt,
                )
                return _extract_response_text(response)
            except Exception as e:
                last_error = e
                if attempt < max_retries:
                    time.sleep(1.5 * (attempt + 1))
                continue

    raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")


def _parse_json_block(raw_text: str) -> Dict[str, Any]:
    """Extract and parse a JSON object from LLM output."""
    text = (raw_text or "").strip()
    # Strip markdown code fences if present
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start:end + 1]

    return json.loads(text)


def call_gemini_json(prompt: str, model: str = DEFAULT_GEMINI_MODEL) -> Dict[str, Any]:
    """Call Gemini and parse a structured JSON object with one automatic repair retry."""
    raw = call_gemini(prompt, model=model)
    try:
        return _parse_json_block(raw)
    except Exception as first_err:
        repair_prompt = (
            "Convert the following content into a single valid RFC 8259 JSON object. "
            "Output ONLY the raw JSON object with no markdown fences and no commentary. "
            f"Previous parse error: {first_err}\n\n"
            f"CONTENT:\n{raw}"
        )
        repaired = call_gemini(repair_prompt, model=model)
        return _parse_json_block(repaired)
