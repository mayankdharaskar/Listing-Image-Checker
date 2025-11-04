import os
import openai
import json
import re
from typing import Dict, Any

# Load API key from environment
OPENAI_KEY = os.environ.get("OPENAI_API_KEY")
if OPENAI_KEY:
    openai.api_key = OPENAI_KEY

BASE_PROMPT = """
You are an assistant that inspects text extracted from product listing images.

Given the extracted text (provided below), do these things and return a strict JSON object:

1) corrected_text: a single corrected version preserving meaning (string).
2) line_replacements: a list where each item is { "line_index": int, "orig": "original text", "replacement": "short corrected replacement" } - for up to the first 10 lines.
3) headlines: up to 3 short headline suggestions (max 5 words each) as a JSON array.
4) issues: list of objects { "type": "health_claim"|"legal_claim"|"exaggeration"|"format_issue", "text": "...", "explain": "short explanation" } for flagged items.
5) image_score: integer 0-100 for how image-friendly the text is.
6) notes: optional string.

Return only valid JSON.
EXTRACTED_TEXT:
"""

def analyze_text_with_openai(extracted_text: str) -> Dict[str, Any]:
    """
    Calls OpenAI to analyze extracted text and returns a parsed dict.
    Raises RuntimeError if OPENAI_API_KEY is not set.
    """
    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY not set in environment")

    prompt = BASE_PROMPT + extracted_text
    # Use a common available model; change if you have other access
    model = "gpt-3.5-turbo"
    resp = openai.ChatCompletion.create(
        model=model,
        messages=[{"role": "system", "content": "You are a helpful assistant."},
                  {"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=600,
    )
    text = resp["choices"][0]["message"]["content"].strip()

    # extract JSON object from response
    m = re.search(r"(\{[\s\S]*\})", text)
    if not m:
        # fallback — return a minimal structure if model didn't return JSON
        return {
            "corrected_text": extracted_text,
            "line_replacements": [],
            "headlines": [],
            "issues": [],
            "image_score": 0,
            "notes": "No JSON returned by LLM. Raw: " + text[:400]
        }
    try:
        return json.loads(m.group(1))
    except Exception as e:
        return {
            "corrected_text": extracted_text,
            "line_replacements": [],
            "headlines": [],
            "issues": [],
            "image_score": 0,
            "notes": f"JSON parse error: {e}. Raw: {text[:400]}"
        }
