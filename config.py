import requests

# ─────────────────────────────────────────
# AI MODEL SETTINGS
# ─────────────────────────────────────────
MODEL_NAME = "mistral:7b"
OLLAMA_URL = "http://localhost:11434/api/generate"

# ─────────────────────────────────────────
# LANGUAGE SETTINGS
# ─────────────────────────────────────────
WHISPER_LANGUAGE = "auto"       # detects Spanish and English automatically
NLU_LANGUAGE = "english"        # JSON from Mistral always in English
RESPONSE_LANGUAGE = "english"   # change to "spanish" if preferred

# ─────────────────────────────────────────
# LOCATION — AUTO DETECTED VIA IP
# ─────────────────────────────────────────
def get_location():
    """Detects current city and coordinates using IP geolocation."""
    try:
        response = requests.get("http://ip-api.com/json/", timeout=5)
        data = response.json()

        if data["status"] == "success":
            return {
                "city": data["city"],
                "country": data["country"],
                "latitude": data["lat"],
                "longitude": data["lon"]
            }
        else:
            print("[config] Location detection failed — using default (Waterloo)")
            return _default_location()

    except Exception as e:
        print(f"[config] Could not reach ip-api.com: {e} — using default (Waterloo)")
        return _default_location()


def _default_location():
    """Fallback location in case IP detection fails."""
    return {
        "city": "Waterloo",
        "country": "Canada",
        "latitude": 43.4643,
        "longitude": -80.5204
    }


# Runs once when the app starts
LOCATION = get_location()

# ─────────────────────────────────────────
# DATA FILES
# ─────────────────────────────────────────
NOTES_FILE = "data/notes.json"
CALENDAR_FILE = "data/calendar.json"

# ─────────────────────────────────────────
# API URLS
# ─────────────────────────────────────────
WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"
WIKIPEDIA_API_URL = "https://en.wikipedia.org/api/rest_v1/page/summary"
IP_GEOLOCATION_URL = "http://ip-api.com/json/"