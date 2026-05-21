import requests
from config import WIKIPEDIA_API_URL, OLLAMA_URL, MODEL_NAME, RESPONSE_LANGUAGE


# ─────────────────────────────────────────────
#  Private helpers
# ─────────────────────────────────────────────

def _fetch_summary(topic: str) -> dict | None:
    """
    Call the Wikipedia REST API to get the summary for a topic.
    Returns a dict with 'title' and 'extract', or None if not found.
    """
    # Wikipedia API expects underscores instead of spaces
    slug = topic.strip().replace(" ", "_")
    url  = f"{WIKIPEDIA_API_URL}/{slug}"

    try:
        response = requests.get(url, timeout=8, headers={"User-Agent": "MemoAssistant/1.0"})

        if response.status_code == 404:
            return None

        response.raise_for_status()
        data = response.json()

        # 'extract' is the plain-text summary Wikipedia returns
        return {
            "title":   data.get("title", topic),
            "extract": data.get("extract", "").strip(),
        }

    except Exception:
        return None


def _mistral_summarize(title: str, extract: str) -> str:
    """
    Pass the Wikipedia extract to Mistral for a clean, conversational summary.
    Returns the model's response as a plain string.
    """
    prompt = (
        f"Summarize the following Wikipedia article about '{title}' "
        f"in 2–3 clear sentences in {RESPONSE_LANGUAGE}. "
        f"Be conversational and informative. Do not mention Wikipedia.\n\n"
        f"Article:\n{extract[:2000]}"  # cap at 2000 chars to stay within context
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
        # If Mistral fails, fall back to the raw Wikipedia extract (first 300 chars)
        return extract[:300] + ("..." if len(extract) > 300 else "")


def _disambiguate(topic: str) -> str | None:
    """
    Try common disambiguation suffixes if the first lookup fails.
    Example: 'python' → 'Python_(programming_language)'
    Returns a working extract or None.
    """
    suffixes = [
        "(programming_language)", "(film)", "(band)",
        "(musician)", "(country)", "(city)", "(sport)",
    ]
    for suffix in suffixes:
        slug = f"{topic.strip().replace(' ', '_')}_{suffix}"
        url  = f"{WIKIPEDIA_API_URL}/{slug}"
        try:
            r = requests.get(url, timeout=6, headers={"User-Agent": "MemoAssistant/1.0"})
            if r.status_code == 200:
                data = r.json()
                extract = data.get("extract", "").strip()
                if extract and "may refer to" not in extract[:100]:
                    return extract
        except Exception:
            continue
    return None


# ─────────────────────────────────────────────
#  Public entry point
# ─────────────────────────────────────────────

def handle(entities: dict) -> str:
    """
    Entry point called by intent_router.
    Expected entity keys (from Mistral NLU):
      topic / query / subject — what the user wants to look up
    """
    topic = (
        entities.get("topic")
        or entities.get("query")
        or entities.get("subject")
        or ""
    ).strip()

    if not topic:
        return "❓ Please specify a topic to search. Example: 'search Wikipedia for black holes'."

    # Step 1 — try direct lookup
    result = _fetch_summary(topic)

    # Step 2 — if not found or it's a disambiguation page, try suffixes
    if not result or "may refer to" in result["extract"][:100]:
        fallback_extract = _disambiguate(topic)
        if fallback_extract:
            result = {"title": topic.title(), "extract": fallback_extract}
        else:
            return (
                f"❌ Could not find a Wikipedia article for '{topic}'. "
                f"Try being more specific, e.g. 'Python programming language'."
            )

    # Step 3 — summarize with Mistral
    summary = _mistral_summarize(result["title"], result["extract"])

    return f"📖 {result['title']}:\n{summary}"