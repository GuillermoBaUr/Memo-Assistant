import json
import requests
from config import OLLAMA_URL, MODEL_NAME


# ─────────────────────────────────────────────
#  Intent schema definitions
#  Each intent declares the entities Mistral
#  should extract for it. This drives the prompt
#  dynamically — adding a new intent = one entry here.
# ─────────────────────────────────────────────

INTENT_SCHEMAS = {
    "add_note": {
        "action":   "add | list | read",
        "text":     "the note content (string)",
        "topic":    "category or subject (string, default: general)",
        "priority": "high | medium | normal | low (default: normal)",
    },
    "schedule_meeting": {
        "action":  "schedule | list | cancel",
        "person":  "name of the other person (string)",
        "day":     "day name or date (string)",
        "time":    "time of the meeting (string)",
    },
    "get_weather": {
        "location": "city name if specified, otherwise empty string",
    },
    "search_wiki": {
        "topic": "the subject to look up on Wikipedia (string)",
    },
    "get_summary": {},  # no entities needed
    "draft_email": {
        "recipient": "name or role of the email recipient (string)",
        "topic":     "main idea or purpose of the email (string)",
        "tone":      "formal | informal | urgent | apologetic | followup (default: formal)",
        "extra":     "any additional context to include (string, optional)",
    },
    "search_notes": {
        "keyword":  "word or phrase to search for (string, optional)",
        "day":      "day name or date filter (string, optional)",
        "priority": "high | medium | normal | low (optional)",
        "person":   "name to search for in notes (string, optional)",
    },
}


# ─────────────────────────────────────────────
#  Private helpers
# ─────────────────────────────────────────────

def _build_prompt(text: str) -> str:
    """
    Build the NLU prompt. Shows Mistral all intents and their schemas
    so it can pick the right one and extract the right entities.
    """
    schema_block = json.dumps(INTENT_SCHEMAS, indent=2, ensure_ascii=False)

    return (
        "You are an NLU parser. Extract the intent and entities from the user's input.\n\n"
        "Available intents and their entity schemas:\n"
        f"{schema_block}\n\n"
        "Rules:\n"
        "- Respond ONLY with a raw JSON object. No markdown, no backticks, no explanation.\n"
        "- Choose exactly ONE intent from the list above.\n"
        "- Extract only entities defined in that intent's schema.\n"
        "- If an entity is not mentioned, omit it or use its default.\n"
        "- Translate entity values to English (e.g. 'martes' → 'tuesday').\n"
        "- Set confidence between 0.0 and 1.0.\n\n"
        "Response format:\n"
        '{"intent": "string", "entities": {}, "confidence": 0.0}\n\n'
        f'User input: "{text}"'
    )


def _clean_response(raw: str) -> str:
    """Strip markdown backticks Mistral sometimes adds despite instructions."""
    return raw.replace("```json", "").replace("```", "").strip()


def _validate(parsed: dict) -> bool:
    """
    Basic structural validation.
    Returns True if the parsed object has the minimum required shape.
    """
    return (
        isinstance(parsed, dict)
        and "intent" in parsed
        and isinstance(parsed.get("intent"), str)
        and parsed["intent"] in INTENT_SCHEMAS
        and "entities" in parsed
        and isinstance(parsed["entities"], dict)
    )


def _call_mistral(prompt: str) -> str:
    """Send the prompt to Ollama and return the raw response string."""
    payload = {
        "model":  MODEL_NAME,
        "prompt": prompt,
        "stream": False,
    }
    response = requests.post(OLLAMA_URL, json=payload, timeout=20)
    response.raise_for_status()
    return response.json().get("response", "").strip()


# ─────────────────────────────────────────────
#  Public entry point
# ─────────────────────────────────────────────

def parse(text: str) -> dict:
    """
    Parse a raw text string into a structured NLU result.

    Returns:
      {
        "intent":     str,   — one of the keys in INTENT_SCHEMAS
        "entities":   dict,  — extracted key-value pairs
        "confidence": float, — model's self-reported confidence
        "raw_text":   str,   — original input, passed through for logging
      }

    On any failure, returns a safe fallback dict with intent="unknown"
    so the router can handle it gracefully without crashing.
    """
    if not text or not text.strip():
        return {"intent": "unknown", "entities": {}, "confidence": 0.0, "raw_text": text}

    prompt = _build_prompt(text.strip())

    try:
        raw      = _call_mistral(prompt)
        cleaned  = _clean_response(raw)
        parsed   = json.loads(cleaned)

        if not _validate(parsed):
            raise ValueError(f"Invalid structure: {parsed}")

        parsed["raw_text"] = text
        return parsed

    except json.JSONDecodeError as e:
        return {
            "intent":     "unknown",
            "entities":   {},
            "confidence": 0.0,
            "raw_text":   text,
            "error":      f"JSON parse error: {e}",
        }
    except Exception as e:
        return {
            "intent":     "unknown",
            "entities":   {},
            "confidence": 0.0,
            "raw_text":   text,
            "error":      str(e),
        }