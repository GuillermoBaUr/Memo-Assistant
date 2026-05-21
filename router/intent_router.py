from handlers import notes, calendar, weather, wikipedia, summary, email_draft, search


# ─────────────────────────────────────────────
#  Route table
#  intent string → handler function
#  To add a new intent: one line here + a new handler file.
#  No if/else chains anywhere.
# ─────────────────────────────────────────────

ROUTES = {
    "add_note":         notes.handle,
    "schedule_meeting": calendar.handle,
    "get_weather":      weather.handle,
    "search_wiki":      wikipedia.handle,
    "get_summary":      summary.handle,
    "draft_email":      email_draft.handle,
    "search_notes":     search.handle,
}


# ─────────────────────────────────────────────
#  Fallback handler
# ─────────────────────────────────────────────

def _handle_unknown(entities: dict) -> str:
    """
    Called when the intent is 'unknown' or not in ROUTES.
    Gives the user a helpful nudge without exposing internals.
    """
    raw = entities.get("raw_text", "")
    if raw:
        return (
            f"🤔 I didn't understand: \"{raw}\"\n"
            f"Try something like:\n"
            f"  • 'schedule a meeting with Juan on Friday at 3'\n"
            f"  • 'save a note: review the contract'\n"
            f"  • 'what's the weather'\n"
            f"  • 'give me my daily summary'\n"
            f"  • 'search Wikipedia for black holes'\n"
            f"  • 'draft an email to María about the report'\n"
            f"  • 'search my notes for contract'"
        )
    return "🤔 I didn't understand that. Could you rephrase?"


# ─────────────────────────────────────────────
#  Public entry point
# ─────────────────────────────────────────────

def route(nlu_result: dict) -> str:
    """
    Receive a parsed NLU result from mistral_parser.parse()
    and dispatch to the correct handler.

    Args:
      nlu_result: {
        "intent":     str,
        "entities":   dict,
        "confidence": float,
        "raw_text":   str,
      }

    Returns:
      The handler's response string, ready for TTS or display.
    """
    intent   = nlu_result.get("intent", "unknown")
    entities = nlu_result.get("entities", {})

    # Pass raw_text through to entities so _handle_unknown can use it
    entities["raw_text"] = nlu_result.get("raw_text", "")

    # Low confidence warning — still route, but flag it
    confidence = nlu_result.get("confidence", 1.0)
    prefix = ""
    if confidence < 0.5:
        prefix = "⚠️ Low confidence — doing my best:\n\n"

    handler = ROUTES.get(intent, _handle_unknown)
    result  = handler(entities)

    return f"{prefix}{result}"