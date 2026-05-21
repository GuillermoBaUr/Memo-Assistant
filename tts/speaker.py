import subprocess
import sys
import threading
from config import RESPONSE_LANGUAGE


# ─────────────────────────────────────────────
#  Language → TTS voice mapping
#  Maps RESPONSE_LANGUAGE values to the best
#  available system voice for that language.
#  Windows voices installed by default:
#    - Microsoft David  (en-US, male)
#    - Microsoft Zira   (en-US, female)
#    - Microsoft Helena (es-ES, female) — if Spanish pack installed
#    - Microsoft Sabina (es-MX, female) — if Spanish pack installed
# ─────────────────────────────────────────────

VOICE_MAP = {
    "spanish": "Microsoft Helena Desktop",   # es-ES
    "español": "Microsoft Helena Desktop",
    "english": "Microsoft Zira Desktop",     # en-US
    "inglés":  "Microsoft Zira Desktop",
}

FALLBACK_VOICE = None   # None = use system default voice


# ─────────────────────────────────────────────
#  Private helpers
# ─────────────────────────────────────────────

def _get_voice() -> str | None:
    """Return the preferred voice name for the configured language, or None for default."""
    lang = RESPONSE_LANGUAGE.strip().lower() if RESPONSE_LANGUAGE else ""
    return VOICE_MAP.get(lang, FALLBACK_VOICE)


def _speak_windows(text: str, voice: str | None) -> None:
    """
    Use Windows SAPI (Speech API) via PowerShell to speak text.
    Runs synchronously but in a way that doesn't block Python's signal handling.
    """
    safe_text = text.replace("'", "''").replace('"', '`"')

    assembly = "Add-Type -AssemblyName System.Speech; "
    init     = "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; "

    if voice:
        script = (
            assembly + init +
            f"try {{ $synth.SelectVoice('{voice}') }} catch {{}}; "
            f"$synth.Speak('{safe_text}');"
        )
    else:
        script = assembly + init + f"$synth.Speak('{safe_text}');"

    proc = subprocess.Popen(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    proc.wait()


def _speak_pyttsx3(text: str, voice: str | None) -> None:
    """
    Fallback TTS using pyttsx3 (cross-platform, offline).
    Used if PowerShell is unavailable or fails.
    Requires: pip install pyttsx3
    """
    import pyttsx3
    engine = pyttsx3.init()

    if voice:
        voices = engine.getProperty("voices")
        for v in voices:
            if voice.lower() in v.name.lower():
                engine.setProperty("voice", v.id)
                break

    engine.setProperty("rate", 165)    # words per minute — comfortable listening pace
    engine.setProperty("volume", 1.0)
    engine.say(text)
    engine.runAndWait()


def _clean_for_speech(text: str) -> str:
    """
    Remove symbols that sound awkward when read aloud.
    Keeps punctuation that affects natural speech rhythm.
    """
    replacements = {
        "✅": "", "❌": "", "⚠️": "", "📅": "", "📋": "",
        "🔍": "", "📖": "", "📧": "", "🌤️": "", "🌅": "",
        "🎙️": "", "⏹️": "", "🔄": "", "📝": "", "🔇": "",
        "🔴": "high priority —", "🟡": "medium priority —",
        "🟢": "", "🔵": "low priority —",
        "  ": " ",   # collapse double spaces
    }
    for symbol, replacement in replacements.items():
        text = text.replace(symbol, replacement)
    return text.strip()


# ─────────────────────────────────────────────
#  Public entry point
# ─────────────────────────────────────────────

def speak(text: str, blocking: bool = True) -> None:
    """
    Convert text to speech using the configured language voice.

    Args:
      text:     The text to speak. Emojis and symbols are cleaned automatically.
      blocking: If True (default), wait until speech finishes before returning.
                If False, speak in a background thread (fire-and-forget).

    TTS priority:
      1. Windows SAPI via PowerShell (primary — no extra install)
      2. pyttsx3 (fallback — requires pip install pyttsx3)
      3. Print to console only (last resort — always works)
    """
    if not text or not text.strip():
        return

    clean_text = _clean_for_speech(text)
    voice      = _get_voice()

    def _do_speak():
        # Try Windows SAPI first
        if sys.platform == "win32":
            try:
                _speak_windows(clean_text, voice)
                return
            except Exception as e:
                print(f"⚠️ Windows TTS failed ({e}), trying pyttsx3...")

        # Fallback: pyttsx3
        try:
            _speak_pyttsx3(clean_text, voice)
            return
        except ImportError:
            pass   # pyttsx3 not installed — fall through
        except Exception as e:
            print(f"⚠️ pyttsx3 TTS failed ({e})")

        # Last resort: print only
        print(f"🔊 [TTS unavailable] {clean_text}")

    if blocking:
        _do_speak()
    else:
        thread = threading.Thread(target=_do_speak, daemon=True)
        thread.start()