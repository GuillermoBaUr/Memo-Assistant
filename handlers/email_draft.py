import requests
from config import OLLAMA_URL, MODEL_NAME, RESPONSE_LANGUAGE


# ─────────────────────────────────────────────
#  Private helpers
# ─────────────────────────────────────────────

TONE_MAP = {
    "formal":     "formal and professional",
    "informal":   "friendly and informal",
    "friendly":   "friendly and informal",
    "urgent":     "urgent and direct",
    "apologetic": "apologetic and empathetic",
    "followup":   "polite follow-up",
    "follow-up":  "polite follow-up",
}

DEFAULT_TONE = "formal and professional"


def _resolve_tone(raw_tone: str | None) -> str:
    """Map a raw tone entity to a descriptive string for the prompt."""
    if not raw_tone:
        return DEFAULT_TONE
    return TONE_MAP.get(raw_tone.strip().lower(), DEFAULT_TONE)


def _build_prompt(recipient: str, topic: str, tone: str, extra: str) -> str:
    """
    Assemble the Mistral prompt for email drafting.
    Instructs the model to return subject + body as plain text.
    """
    extra_instruction = f"\nAdditional context: {extra}" if extra else ""

    return (
        f"Write a {tone} email in {RESPONSE_LANGUAGE}.\n"
        f"Recipient: {recipient}\n"
        f"Topic / main idea: {topic}\n"
        f"{extra_instruction}\n\n"
        f"Format your response EXACTLY like this — no extra text before or after:\n"
        f"SUBJECT: <subject line here>\n\n"
        f"<email body here>"
    )


def _call_mistral(prompt: str) -> str:
    """Send the prompt to Mistral via Ollama and return the raw response string."""
    payload = {
        "model":  MODEL_NAME,
        "prompt": prompt,
        "stream": False,
    }
    response = requests.post(OLLAMA_URL, json=payload, timeout=30)
    response.raise_for_status()
    return response.json().get("response", "").strip()


def _parse_draft(raw: str) -> tuple[str, str]:
    """
    Split Mistral's response into (subject, body).
    Expected format:
      SUBJECT: <subject>
      <blank line>
      <body>
    Falls back gracefully if the format isn't followed.
    """
    lines = raw.strip().splitlines()

    subject = ""
    body_lines = []
    past_subject = False

    for line in lines:
        if not past_subject and line.upper().startswith("SUBJECT:"):
            subject = line[len("SUBJECT:"):].strip()
            past_subject = True
        elif past_subject:
            body_lines.append(line)

    body = "\n".join(body_lines).strip()

    # Fallback: if model ignored the format, treat everything as body
    if not subject:
        subject = "(no subject)"
        body = raw.strip()

    return subject, body


# ─────────────────────────────────────────────
#  Public entry point
# ─────────────────────────────────────────────

def handle(entities: dict) -> str:
    """
    Entry point called by intent_router.
    Expected entity keys (from Mistral NLU):
      recipient / person  — who the email is to
      topic / subject     — main idea or purpose of the email
      tone                — optional: formal | informal | urgent | apologetic | followup
      extra / details     — optional: any additional context to include
    """
    recipient = (
        entities.get("recipient")
        or entities.get("person")
        or "the recipient"
    ).strip()

    topic = (
        entities.get("topic")
        or entities.get("subject")
        or entities.get("idea")
        or ""
    ).strip()

    if not topic:
        return (
            "❓ Please describe what the email should be about. "
            "Example: 'draft an email to Juan about rescheduling Tuesday's meeting'."
        )

    raw_tone = entities.get("tone", "")
    tone     = _resolve_tone(raw_tone)
    extra    = entities.get("extra") or entities.get("details") or ""

    # Build prompt and call Mistral
    prompt = _build_prompt(recipient, topic, tone, extra)

    try:
        raw_response     = _call_mistral(prompt)
        subject, body    = _parse_draft(raw_response)

        return (
            f"📧 Email draft:\n\n"
            f"To: {recipient}\n"
            f"Subject: {subject}\n\n"
            f"{body}"
        )

    except Exception as e:
        return f"❌ Could not generate email draft. Make sure Ollama is running. ({e})"