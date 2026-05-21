import numpy as np
import pyaudio
import whisper
from config import WHISPER_LANGUAGE


# ─────────────────────────────────────────────
#  Audio capture settings
# ─────────────────────────────────────────────

SAMPLE_RATE    = 16000   # Hz — Whisper's native sample rate
CHANNELS       = 1       # mono
FORMAT         = pyaudio.paInt16
CHUNK          = 1024    # frames per buffer read
SILENCE_LIMIT  = 2.0     # seconds of silence before stopping
SILENCE_THRESH = 500     # RMS amplitude below this = silence
MAX_DURATION   = 30      # hard cap in seconds — prevents runaway recordings


# ─────────────────────────────────────────────
#  Module-level model cache
#  Whisper loads once at first use, then stays
#  in memory for the session (~1–2 sec load time)
# ─────────────────────────────────────────────

_whisper_model = None

def _get_model():
    """Load the Whisper model once and cache it for the session."""
    global _whisper_model
    if _whisper_model is None:
        print("⏳ Loading Whisper model (first use only)...")
        # 'base' balances speed and accuracy well on the RTX 3000
        # upgrade to 'small' or 'medium' for better Spanish accuracy if VRAM allows
        _whisper_model = whisper.load_model("base")
        print("✅ Whisper model ready.")
    return _whisper_model


# ─────────────────────────────────────────────
#  Private helpers
# ─────────────────────────────────────────────

def _rms(data: bytes) -> float:
    """
    Calculate the RMS (Root Mean Square) amplitude of a audio chunk.
    Used to detect silence — low RMS = quiet = user stopped speaking.
    """
    import struct
    count  = len(data) // 2
    shorts = struct.unpack(f"{count}h", data)
    if count == 0:
        return 0.0
    sum_sq = sum(s * s for s in shorts)
    return (sum_sq / count) ** 0.5


def _record_until_silence() -> bytes:
    """
    Open the microphone and record until:
      - SILENCE_LIMIT seconds of continuous silence detected, OR
      - MAX_DURATION seconds total elapsed
    Returns raw PCM bytes (16-bit mono 16kHz).
    """
    pa     = pyaudio.PyAudio()
    stream = pa.open(
        format=FORMAT,
        channels=CHANNELS,
        rate=SAMPLE_RATE,
        input=True,
        frames_per_buffer=CHUNK,
    )

    print("🎙️  Listening... (speak now)")

    frames          = []
    silent_chunks   = 0
    total_chunks    = 0
    chunks_per_sec  = SAMPLE_RATE // CHUNK
    silence_limit_chunks = int(SILENCE_LIMIT * chunks_per_sec)
    max_chunks           = int(MAX_DURATION * chunks_per_sec)

    try:
        while total_chunks < max_chunks:
            data = stream.read(CHUNK, exception_on_overflow=False)
            frames.append(data)
            total_chunks += 1

            if _rms(data) < SILENCE_THRESH:
                silent_chunks += 1
            else:
                silent_chunks = 0  # reset on any sound

            # Stop only after we've recorded at least 0.5 sec of audio
            min_chunks = int(0.5 * chunks_per_sec)
            if silent_chunks >= silence_limit_chunks and total_chunks > min_chunks:
                break

    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()

    print("⏹️  Recording stopped.")
    return b"".join(frames)


def _pcm_to_numpy(pcm: bytes) -> np.ndarray:
    """
    Convert raw PCM bytes directly to a float32 numpy array.
    Whisper.transcribe() accepts np.ndarray natively — no ffmpeg needed,
    no temp file needed, no disk I/O.
    """
    audio_np = np.frombuffer(pcm, dtype=np.int16)
    # Whisper expects float32 in range [-1.0, 1.0]
    return audio_np.astype(np.float32) / 32768.0


# ─────────────────────────────────────────────
#  Public entry point
# ─────────────────────────────────────────────

def listen() -> str:
    """
    Record from the microphone until silence, then transcribe with Whisper.

    Returns:
      Transcribed text string (may be empty if nothing was heard).

    Language behaviour:
      - WHISPER_LANGUAGE = "auto"  → Whisper detects Spanish or English automatically
      - WHISPER_LANGUAGE = "es"    → force Spanish
      - WHISPER_LANGUAGE = "en"    → force English
    """
    pcm   = _record_until_silence()
    audio = _pcm_to_numpy(pcm)
    model = _get_model()

    # Whisper transcribe options
    options = {"fp16": False}   # fp16=False avoids warnings on CPU fallback
    if WHISPER_LANGUAGE and WHISPER_LANGUAGE.lower() != "auto":
        options["language"] = WHISPER_LANGUAGE

    print("🔄 Transcribing...")
    result = model.transcribe(audio, **options)
    text   = result.get("text", "").strip()

    if text:
        print(f"📝 Heard: \"{text}\"")
    else:
        print("🔇 Nothing transcribed.")

    return text