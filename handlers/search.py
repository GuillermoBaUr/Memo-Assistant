import re
from datetime import date
from handlers.notes import _load_notes
from handlers.calendar import _resolve_day


# ─────────────────────────────────────────────
#  Private helpers
# ─────────────────────────────────────────────

PRIORITY_ICONS = {"high": "🔴", "medium": "🟡", "normal": "🟢", "low": "🔵"}


def _format_note(note: dict) -> str:
    """Format a single note for display."""
    icon     = PRIORITY_ICONS.get(note.get("priority", "normal"), "🟢")
    date_str = note.get("date", "")
    text     = note.get("text", "")
    topic    = note.get("topic", "")
    topic_tag = f" [{topic}]" if topic and topic != "general" else ""
    return f"  {icon}{topic_tag} {text}  ({date_str})"


def _match_keyword(note: dict, keyword: str) -> bool:
    """Return True if the keyword appears anywhere in the note's text or topic."""
    keyword = keyword.lower()
    return (
        keyword in note.get("text", "").lower()
        or keyword in note.get("topic", "").lower()
    )


def _match_date(note: dict, target_date: str) -> bool:
    """Return True if the note's date matches the target ISO date."""
    return note.get("date", "") == target_date


def _match_priority(note: dict, priority: str) -> bool:
    """Return True if the note's priority matches."""
    return note.get("priority", "normal").lower() == priority.lower()


def _apply_filters(notes: list, entities: dict) -> tuple[list, list[str]]:
    """
    Apply all available filters from entities to the notes list.
    Returns (filtered_notes, list_of_active_filter_descriptions).
    Filters are ANDed together — each one narrows the results further.
    """
    active_filters = []

    # --- Keyword filter ---
    keyword = (
        entities.get("keyword")
        or entities.get("query")
        or entities.get("topic")
        or ""
    ).strip()

    if keyword:
        notes = [n for n in notes if _match_keyword(n, keyword)]
        active_filters.append(f"keyword='{keyword}'")

    # --- Date filter ---
    raw_day = (
        entities.get("dia")
        or entities.get("day")
        or entities.get("date")
        or ""
    ).strip()

    if raw_day:
        target_date = _resolve_day(raw_day)
        notes = [n for n in notes if _match_date(n, target_date)]
        active_filters.append(f"date='{target_date}'")

    # --- Priority filter ---
    priority = entities.get("priority", "").strip()
    if priority:
        notes = [n for n in notes if _match_priority(n, priority)]
        active_filters.append(f"priority='{priority}'")

    # --- Person filter (searches text for the name) ---
    person = (
        entities.get("persona")
        or entities.get("person")
        or ""
    ).strip()

    if person:
        notes = [n for n in notes if person.lower() in n.get("text", "").lower()]
        active_filters.append(f"person='{person}'")

    return notes, active_filters


def _sort_notes(notes: list) -> list:
    """
    Sort notes by:
      1. Priority (high → medium → normal → low)
      2. Date (most recent first)
    """
    priority_order = {"high": 0, "medium": 1, "normal": 2, "low": 3}
    return sorted(
        notes,
        key=lambda n: (
            priority_order.get(n.get("priority", "normal"), 2),
            n.get("date", ""),
        ),
        reverse=False,  # priority ascending (high first), date descending handled below
    )


def _sort_notes(notes: list) -> list:
    """Sort notes: high priority first, then most recent date first."""
    priority_order = {"high": 0, "medium": 1, "normal": 2, "low": 3}
    return sorted(
        notes,
        key=lambda n: (
            priority_order.get(n.get("priority", "normal"), 2),
            # Negate date string for descending — ISO format sorts lexicographically
            tuple(-ord(c) for c in n.get("date", "1900-01-01")),
        ),
    )


# ─────────────────────────────────────────────
#  Public entry point
# ─────────────────────────────────────────────

def handle(entities: dict) -> str:
    """
    Entry point called by intent_router.
    Filters notes.json by any combination of:
      keyword / query / topic  — text search
      dia / day / date         — date filter (resolves weekday names)
      priority                 — high | medium | normal | low
      persona / person         — name mentioned in the note text

    All filters are optional and can be combined.
    With no filters, returns all notes sorted by priority then date.
    """
    all_notes = _load_notes()

    if not all_notes:
        return "📭 No notes found. Try saving some first."

    filtered, active_filters = _apply_filters(all_notes, entities)

    if not filtered:
        filter_desc = " and ".join(active_filters) if active_filters else "those criteria"
        return f"🔍 No notes matched {filter_desc}."

    sorted_notes = _sort_notes(filtered)

    # Build header
    if active_filters:
        filter_desc = " | ".join(active_filters)
        header = f"🔍 Found {len(sorted_notes)} note(s) — {filter_desc}:\n"
    else:
        header = f"📋 All notes ({len(sorted_notes)}):\n"

    lines = [header]
    lines.extend(_format_note(n) for n in sorted_notes)

    return "\n".join(lines)