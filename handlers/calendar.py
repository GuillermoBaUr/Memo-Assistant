import json
import os
from datetime import datetime, date
from config import CALENDAR_FILE


# ─────────────────────────────────────────────
#  Private helpers
# ─────────────────────────────────────────────

def _load_events() -> list:
    """Load all events from calendar.json. Returns empty list if file doesn't exist."""
    if not os.path.exists(CALENDAR_FILE):
        return []
    with open(CALENDAR_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_events(events: list) -> None:
    """Persist the full events list to calendar.json."""
    os.makedirs(os.path.dirname(CALENDAR_FILE), exist_ok=True)
    with open(CALENDAR_FILE, "w", encoding="utf-8") as f:
        json.dump(events, f, indent=2, ensure_ascii=False)


def _resolve_day(raw_day: str) -> str:
    """
    Convert a relative or weekday name into an ISO date string (YYYY-MM-DD).
    Falls back to the raw string if it can't be resolved.

    Handles:
      - 'today', 'tomorrow'
      - Weekday names in English and Spanish
      - Already-formatted dates (YYYY-MM-DD) passed through unchanged
    """
    if not raw_day:
        return str(date.today())

    normalized = raw_day.strip().lower()

    if normalized == "today" or normalized == "hoy":
        return str(date.today())

    if normalized == "tomorrow" or normalized == "mañana":
        from datetime import timedelta
        return str(date.today() + timedelta(days=1))

    # Weekday resolution — find the NEXT occurrence of the named day
    weekday_map = {
        "monday": 0,    "lunes": 0,
        "tuesday": 1,   "martes": 1,
        "wednesday": 2, "miércoles": 2, "miercoles": 2,
        "thursday": 3,  "jueves": 3,
        "friday": 4,    "viernes": 4,
        "saturday": 5,  "sábado": 5, "sabado": 5,
        "sunday": 6,    "domingo": 6,
    }

    if normalized in weekday_map:
        from datetime import timedelta
        target_weekday = weekday_map[normalized]
        today = date.today()
        days_ahead = (target_weekday - today.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7  # always move forward, never stay on today
        return str(today + timedelta(days=days_ahead))

    # Already an ISO date or unrecognized — return as-is
    return raw_day


def _normalize_time(raw_time: str) -> str:
    """
    Normalize time to HH:MM 24-hour format.
    Handles: '3', '3pm', '15', '15:00', '3:30pm'.
    Falls back to the raw string if parsing fails.
    """
    if not raw_time:
        return "00:00"

    t = raw_time.strip().lower().replace(" ", "")

    try:
        # Try common formats in order
        for fmt in ("%I:%M%p", "%I%p", "%H:%M", "%H"):
            try:
                parsed = datetime.strptime(t, fmt)
                return parsed.strftime("%H:%M")
            except ValueError:
                continue
    except Exception:
        pass

    return raw_time  # return unchanged if nothing matched


def _check_conflict(events: list, event_date: str, event_time: str) -> dict | None:
    """
    Return the first existing event that shares the same date and time slot.
    Returns None if the slot is free.
    """
    for event in events:
        if event.get("date") == event_date and event.get("time") == event_time:
            return event
    return None


# ─────────────────────────────────────────────
#  Actions
# ─────────────────────────────────────────────

def _schedule(entities: dict) -> str:
    """Save a new event. Blocks on conflict."""
    person   = entities.get("persona") or entities.get("person", "unknown")
    raw_day  = entities.get("dia")     or entities.get("day", "")
    raw_time = entities.get("hora")    or entities.get("time", "")

    event_date = _resolve_day(raw_day)
    event_time = _normalize_time(raw_time)

    events = _load_events()

    conflict = _check_conflict(events, event_date, event_time)
    if conflict:
        return (
            f"⚠️ Conflict detected: you already have a meeting with "
            f"{conflict.get('person', 'someone')} on {event_date} at {event_time}. "
            f"Please choose a different time."
        )

    event_id = datetime.now().strftime("%Y%m%d%H%M%S%f")
    new_event = {
        "id":         event_id,
        "person":     person,
        "date":       event_date,
        "time":       event_time,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }

    events.append(new_event)
    _save_events(events)

    return f"✅ Meeting with {person} scheduled for {event_date} at {event_time}."


def _list_events(entities: dict) -> str:
    """List events. If 'date' entity is present, filter to that day; otherwise return all."""
    events = _load_events()

    if not events:
        return "📅 No events scheduled yet."

    # Optional filter by day
    raw_filter = entities.get("dia") or entities.get("day", "")
    if raw_filter:
        filter_date = _resolve_day(raw_filter)
        events = [e for e in events if e.get("date") == filter_date]
        if not events:
            return f"📅 No events found for {filter_date}."

    # Sort by date then time
    events_sorted = sorted(events, key=lambda e: (e.get("date", ""), e.get("time", "")))

    lines = ["📅 Scheduled meetings:\n"]
    for e in events_sorted:
        lines.append(f"  • {e['date']} at {e['time']} — {e.get('person', 'unknown')}")
    return "\n".join(lines)


def _cancel(entities: dict) -> str:
    """Cancel an event by person + date + time match."""
    person   = entities.get("persona") or entities.get("person", "")
    raw_day  = entities.get("dia")     or entities.get("day", "")
    raw_time = entities.get("hora")    or entities.get("time", "")

    event_date = _resolve_day(raw_day)
    event_time = _normalize_time(raw_time)

    events = _load_events()
    original_count = len(events)

    events = [
        e for e in events
        if not (
            e.get("date") == event_date
            and e.get("time") == event_time
            and (not person or e.get("person", "").lower() == person.lower())
        )
    ]

    if len(events) == original_count:
        return f"❌ No matching event found to cancel on {event_date} at {event_time}."

    _save_events(events)
    return f"🗑️ Meeting on {event_date} at {event_time} cancelled."


# ─────────────────────────────────────────────
#  Public entry point
# ─────────────────────────────────────────────

ACTION_MAP = {
    "schedule":  _schedule,
    "add":       _schedule,
    "list":      _list_events,
    "show":      _list_events,
    "read":      _list_events,
    "cancel":    _cancel,
    "delete":    _cancel,
    "remove":    _cancel,
}

def handle(entities: dict) -> str:
    """
    Entry point called by intent_router.
    Expected entity keys (from Mistral NLU):
      action  — 'schedule' | 'list' | 'cancel'
      persona / person  — name of the other person
      dia / day         — day name or ISO date
      hora / time       — time string
    """
    action = entities.get("action", "schedule").lower()
    handler_fn = ACTION_MAP.get(action, _schedule)
    return handler_fn(entities)