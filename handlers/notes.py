import json
import os
from datetime import datetime
from config import NOTES_FILE


# ─────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────
def _load_notes() -> list:
    """Reads notes.json and returns a list. Creates file if it doesn't exist."""
    if not os.path.exists(NOTES_FILE):
        os.makedirs(os.path.dirname(NOTES_FILE), exist_ok=True)
        return []

    with open(NOTES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_notes(notes: list) -> None:
    """Writes the full notes list back to notes.json."""
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        json.dump(notes, f, indent=2, ensure_ascii=False)


# ─────────────────────────────────────────
# HANDLERS
# ─────────────────────────────────────────
def handle(entities: dict) -> str:
    """
    Main entry point called by the router.
    Routes to the correct action based on the 'action' entity.

    Expected entities:
        action  : "add" | "list" | "read"
        text    : note content (required for 'add')
        topic   : optional tag/category
        priority: "high" | "medium" | "low" (optional)
    """
    action = entities.get("action", "add")

    if action == "add":
        return _add_note(entities)
    elif action == "list":
        return _list_notes()
    elif action == "read":
        return _list_notes()
    else:
        return "I didn't understand what you want to do with notes."


def _add_note(entities: dict) -> str:
    """Saves a new note with metadata."""
    text = entities.get("text") or entities.get("content")

    if not text:
        return "I couldn't save the note — no text was provided."

    note = {
        "id": _generate_id(),
        "text": text,
        "topic": entities.get("topic", "general"),
        "priority": entities.get("priority", "medium"),
        "date": datetime.now().strftime("%Y-%m-%d"),
        "time": datetime.now().strftime("%H:%M"),
        "created_at": datetime.now().isoformat()
    }

    notes = _load_notes()
    notes.append(note)
    _save_notes(notes)

    return f"Note saved: '{text}'"


def _list_notes() -> str:
    """Returns a readable summary of all saved notes."""
    notes = _load_notes()

    if not notes:
        return "You have no saved notes."

    lines = [f"You have {len(notes)} note(s):\n"]

    for note in notes:
        priority_icon = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(note.get("priority", "medium"), "🟡")
        lines.append(
            f"{priority_icon} [{note.get('date', '')}] {note.get('text', '')} "
            f"(topic: {note.get('topic', 'general')})"
        )

    return "\n".join(lines)


def _generate_id() -> str:
    """Generates a unique ID based on timestamp."""
    return datetime.now().strftime("%Y%m%d%H%M%S%f")