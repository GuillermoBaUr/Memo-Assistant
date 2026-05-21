"""
Memo-Assistant — main.py
Entry point. Connects all layers end-to-end:

  whisper_listener  →  mistral_parser  →  intent_router  →  handler  →  speaker

Run with:
  conda activate memo-assistant
  python main.py
"""

import sys
from stt.whisper_listener import listen
from nlu.mistral_parser import parse
from router.intent_router import route
from tts.speaker import speak


# ─────────────────────────────────────────────
#  Settings
# ─────────────────────────────────────────────

WAKE_WORD    = None      # set to e.g. "memo" to require a wake word (future feature)
EXIT_PHRASES = {"exit", "quit", "bye", "goodbye", "salir", "adiós", "adios", "chao"}


# ─────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────

def _is_exit(text: str) -> bool:
    """Return True if the user said an exit phrase."""
    return text.strip().lower() in EXIT_PHRASES


def _startup_banner() -> None:
    print()
    print("╔══════════════════════════════════════╗")
    print("║         MEMO ASSISTANT  🎙️            ║")
    print("║  Local AI — Whisper + Mistral 7B     ║")
    print("║  Say 'exit' or 'salir' to quit       ║")
    print("╚══════════════════════════════════════╝")
    print()


def _text_mode() -> str | None:
    """
    Fallback input mode — read from keyboard instead of microphone.
    Useful for testing without audio hardware.
    Activated by running: python main.py --text
    """
    try:
        text = input("⌨️  Type your command: ").strip()
        return text if text else None
    except (EOFError, KeyboardInterrupt):
        return None


# ─────────────────────────────────────────────
#  Main loop
# ─────────────────────────────────────────────

def run(text_mode: bool = False) -> None:
    """
    Main voice loop. Runs until the user says an exit phrase
    or presses Ctrl+C.

    Args:
      text_mode: If True, reads commands from keyboard instead of microphone.
                 Useful for testing handlers without audio.
    """
    _startup_banner()

    if text_mode:
        print("📋 Running in TEXT MODE — type commands instead of speaking.\n")
    else:
        speak("Memo Assistant ready. How can I help you?", blocking=False)

    while True:
        try:
            # ── Layer 1: capture input ──────────────────
            if text_mode:
                raw_text = _text_mode()
                if raw_text is None:
                    continue
            else:
                raw_text = listen()

            if not raw_text:
                print("🔇 Nothing heard — listening again.\n")
                continue

            # ── Exit check ──────────────────────────────
            if _is_exit(raw_text):
                farewell = "Goodbye! See you next time."
                print(f"\n👋 {farewell}")
                speak(farewell)
                sys.exit(0)

            # ── Layer 2: understand ─────────────────────
            print(f"\n🧠 Parsing: \"{raw_text}\"")
            nlu_result = parse(raw_text)
            print(
                f"   Intent: {nlu_result['intent']}  "
                f"(confidence: {nlu_result.get('confidence', '?')})"
            )

            # ── Layer 3 + 4 + 5: route → handler ───────
            response = route(nlu_result)

            # ── Layer 6: respond ────────────────────────
            print(f"\n💬 Response:\n{response}\n")
            speak(response)

        except KeyboardInterrupt:
            print("\n\n👋 Interrupted. Goodbye!")
            sys.exit(0)

        except Exception as e:
            error_msg = f"Something went wrong: {e}"
            print(f"\n❌ {error_msg}")
            speak("Sorry, something went wrong. Please try again.")


# ─────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────

if __name__ == "__main__":
    text_mode = "--text" in sys.argv
    run(text_mode=text_mode)