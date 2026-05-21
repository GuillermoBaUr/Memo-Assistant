import requests
from datetime import date
from config import OLLAMA_URL, MODEL_NAME, RESPONSE_LANGUAGE
from handlers.notes import _load_notes
from handlers.calendar import _load_events
from handlers.weather import get_weather_data


# ─────────────────────────────────────────────
#  Private helpers
# ─────────────────────────────────────────────

def _get_todays_events() -> list:
    """Return all calendar events scheduled for today."""
    today = str(date.today())
    return [e for e in _load_events() if e.get("date") == today]


def _get_pending_notes() -> list:
    """Return all saved notes (summary.py treats all notes as pending)."""
    return _load_notes()


def _build_context_block(notes: list, events: list, weather: dict | None) -> str:
    """
    Assemble a plain-text context block to pass to Mistral.
    Keeps it structured so the model can generate a natural briefing.
    """
    lines = []

    # --- Weather ---
    if weather:
        lines.append(
            f"WEATHER: {weather['city']}, {weather['temperature']}°C "
            f"(feels like {weather['feels_like']}°C), {weather['condition']}. "
            f"High {weather['temp_max']}°C / Low {weather['temp_min']}°C. "
            f"Wind {weather['wind_speed']} km/h."
        )
    else:
        lines.append("WEATHER: unavailable.")

    # --- Today's meetings ---
    if events:
        meeting_lines = [f"  - {e['time']} with {e.get('person', 'unknown')}" for e in events]
        lines.append("MEETINGS TODAY:\n" + "\n".join(meeting_lines))
    else:
        lines.append("MEETINGS TODAY: none.")

    # --- Notes ---
    if notes:
        note_lines = [f"  - [{n.get('priority','normal')}] {n.get('text','')}" for n in notes]
        lines.append(f"PENDING NOTES ({len(notes)}):\n" + "\n".join(note_lines))
    else:
        lines.append("PENDING NOTES: none.")

    return "\n\n".join(lines)


def _mistral_briefing(context: str) -> str:
    """
    Send the assembled context to Mistral and ask for a natural spoken briefing.
    Returns the model's response as a plain string.
    """
    today_str = date.today().strftime("%A, %B %d")

    prompt = (
        f"You are a personal assistant giving a morning briefing for {today_str}.\n"
        f"Using ONLY the data below, generate a natural, conversational spoken summary "
        f"in {RESPONSE_LANGUAGE}. Be warm but concise — 3 to 5 sentences max. "
        f"Do not invent any information not present in the data.\n\n"
        f"DATA:\n{context}"
    )

    payload = {
        "model":  MODEL_NAME,
        "prompt": prompt,
        "stream": False,
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=30)
        response.raise_for_status()
        return response.json().get("response", "").strip()

    except Exception:
        # Mistral unavailable — build a plain fallback summary
        return _plain_fallback(context)


def _plain_fallback(context: str) -> str:
    """
    If Mistral is unreachable, return a simple structured summary
    built directly from the raw data — no model needed.
    """
    return f"📋 Daily summary:\n\n{context}"


# ─────────────────────────────────────────────
#  Public entry point
# ─────────────────────────────────────────────

def handle(entities: dict) -> str:
    """
    Entry point called by intent_router.
    No required entities — all data comes from internal modules.
    Triggered by: 'what do I have today', 'give me my summary', 'daily briefing'.
    """
    # Gather data from all three sources in parallel-friendly order
    notes   = _get_pending_notes()
    events  = _get_todays_events()
    weather = get_weather_data()

    # Assemble structured context block
    context = _build_context_block(notes, events, weather)

    # Ask Mistral to turn it into a natural spoken briefing
    briefing = _mistral_briefing(context)

    return f"🌅 {briefing}"