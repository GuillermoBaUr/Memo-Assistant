import requests
from config import WEATHER_API_URL, LOCATION


# ─────────────────────────────────────────────
#  Private helpers
# ─────────────────────────────────────────────

WMO_CODES = {
    0:  "clear sky",
    1:  "mainly clear",
    2:  "partly cloudy",
    3:  "overcast",
    45: "foggy",
    48: "icy fog",
    51: "light drizzle",
    53: "moderate drizzle",
    55: "heavy drizzle",
    61: "light rain",
    63: "moderate rain",
    65: "heavy rain",
    71: "light snow",
    73: "moderate snow",
    75: "heavy snow",
    80: "rain showers",
    81: "moderate rain showers",
    82: "violent rain showers",
    85: "snow showers",
    95: "thunderstorm",
    99: "thunderstorm with hail",
}


def _describe_code(code: int) -> str:
    """Convert a WMO weather code to a human-readable description."""
    return WMO_CODES.get(code, f"weather code {code}")


def _jacket_advice(temp_c: float, condition: str) -> str:
    """Return a practical tip based on temperature and conditions."""
    if temp_c < 5:
        return "🧥 Heavy coat recommended."
    if temp_c < 12:
        return "🧣 Bring a jacket."
    if temp_c < 18 or "rain" in condition or "drizzle" in condition or "shower" in condition:
        return "🌂 Light jacket or umbrella advisable."
    if "thunderstorm" in condition:
        return "⛈️ Stay indoors if possible."
    return "👕 No jacket needed."


def _fetch_current(lat: float, lon: float) -> dict:
    """
    Call Open-Meteo for current conditions at the given coordinates.
    Returns a dict with temperature, feels_like, condition, wind_speed.
    Raises on network or API errors.
    """
    params = {
        "latitude":               lat,
        "longitude":              lon,
        "current":                "temperature_2m,apparent_temperature,weathercode,windspeed_10m",
        "wind_speed_unit":        "kmh",
        "timezone":               "auto",
    }
    response = requests.get(WEATHER_API_URL, params=params, timeout=8)
    response.raise_for_status()
    data = response.json()

    current = data["current"]
    code    = current["weathercode"]

    return {
        "temperature": round(current["temperature_2m"], 1),
        "feels_like":  round(current["apparent_temperature"], 1),
        "condition":   _describe_code(code),
        "wind_speed":  round(current["windspeed_10m"], 1),
    }


def _fetch_today_range(lat: float, lon: float) -> dict:
    """
    Call Open-Meteo for today's high/low and dominant weather code.
    Returns a dict with temp_max, temp_min, condition_today.
    """
    params = {
        "latitude":   lat,
        "longitude":  lon,
        "daily":      "temperature_2m_max,temperature_2m_min,weathercode",
        "timezone":   "auto",
        "forecast_days": 1,
    }
    response = requests.get(WEATHER_API_URL, params=params, timeout=8)
    response.raise_for_status()
    data = response.json()

    daily = data["daily"]
    code  = daily["weathercode"][0]

    return {
        "temp_max":       round(daily["temperature_2m_max"][0], 1),
        "temp_min":       round(daily["temperature_2m_min"][0], 1),
        "condition_today": _describe_code(code),
    }


# ─────────────────────────────────────────────
#  Public helpers (used by summary.py)
# ─────────────────────────────────────────────

def get_weather_data() -> dict | None:
    """
    Fetch current + daily weather for the configured location.
    Returns a structured dict, or None on failure.
    Called directly by summary.py for daily briefings.
    """
    lat  = LOCATION.get("lat")
    lon  = LOCATION.get("lon")
    city = LOCATION.get("city", "your location")

    if not lat or not lon:
        return None

    try:
        current = _fetch_current(lat, lon)
        today   = _fetch_today_range(lat, lon)
        return {
            "city":            city,
            "temperature":     current["temperature"],
            "feels_like":      current["feels_like"],
            "condition":       current["condition"],
            "wind_speed":      current["wind_speed"],
            "temp_max":        today["temp_max"],
            "temp_min":        today["temp_min"],
            "condition_today": today["condition_today"],
        }
    except Exception:
        return None


# ─────────────────────────────────────────────
#  Public entry point
# ─────────────────────────────────────────────

def handle(entities: dict) -> str:
    """
    Entry point called by intent_router.
    No required entities — location comes from config.py automatically.
    Optional entity:
      location / ciudad — override city name (not yet geocoded, future feature)
    """
    weather = get_weather_data()

    if weather is None:
        return "❌ Could not retrieve weather data. Check your internet connection."

    condition = weather["condition"]
    advice    = _jacket_advice(weather["temperature"], condition)

    return (
        f"🌤️ Weather in {weather['city']}:\n"
        f"  Currently {weather['temperature']}°C (feels like {weather['feels_like']}°C) — {condition}.\n"
        f"  Today's range: {weather['temp_min']}°C – {weather['temp_max']}°C.\n"
        f"  Wind: {weather['wind_speed']} km/h.\n"
        f"  {advice}"
    )