"""Speech-to-text for WhatsApp voice notes (OGG/Opus).

Providers (STT_PROVIDER):
    none   - voice notes get a polite "please type" reply
    mlx    - Whisper on this Mac's Apple Silicon GPU via mlx-whisper; free, recordings never leave the machine.
             Needs `pip install mlx-whisper av` (bot/install-mac-service.sh sets up a venv for this).
    openai - any OpenAI-compatible /audio/transcriptions endpoint:
             OpenAI (whisper-1, gpt-4o-mini-transcribe) or Groq (STT_API_BASE=https://api.groq.com/openai/v1,
             STT_MODEL=whisper-large-v3) which is cheaper and fast
    local  - faster-whisper on CPU (pip install faster-whisper); free
Bhashini (Govt of India, free for Indian languages) is a good future option for Santhali, Kurukh, etc.
"""
import io
import re
import json
import logging
import tempfile
import threading
import time
import urllib.request
import uuid

import config
from net import ssl_ctx

log = logging.getLogger("voice")
_local_model = None
_mlx_lock = threading.Lock()  # one transcription at a time on the GPU
MIN_SECONDS = 0.15  # anything shorter is an accidental tap
MIN_LOUDNESS = 0.003  # RMS below this is silence, where Whisper tends to invent words ("धन्यवाद")


def enabled():
    return config.STT_PROVIDER in ("openai", "local", "mlx")


def warmup():
    """Load the model once at startup so the first voice note is not slow (and the download happens early)."""
    if config.STT_PROVIDER != "mlx":
        return
    try:
        start = time.time()
        _mlx(_silence(1.0), "hi")
        log.info("voice model ready (%s) in %.1fs", config.STT_MLX_MODEL, time.time() - start)
    except Exception:
        log.exception("voice model failed to load")


def transcribe(audio, mime="audio/ogg", lang="hi"):
    """Return the transcript, or None if it failed or came back empty."""
    try:
        if not audio:
            return None
        if config.STT_PROVIDER == "mlx":
            samples = decode(audio)
            if len(samples) < MIN_SECONDS * 16000 or float((samples ** 2).mean() ** 0.5) < MIN_LOUDNESS:
                return None
            text = _mlx(pad(samples), lang)
        elif config.STT_PROVIDER == "openai":
            text = _openai(audio, mime, lang)
        elif config.STT_PROVIDER == "local":
            text = _local(audio, lang)
        else:
            return None
    except Exception:
        log.exception("transcription failed")
        return None
    text = (text or "").strip()
    if text and not plausible(text):
        log.info("discarded implausible transcript (%d chars)", len(text))
        return None
    return text or None


def plausible(text):
    """Whisper sometimes 'hallucinates' on unclear audio: other scripts, or one letter or word repeated over and over.
    Better to ask the user to repeat than to act on that."""
    if re.search(r"[^\u0900-\u097fA-Za-z0-9\s.,?!'\"()\-/:₹%]", text):
        return False
    if re.search(r"(.)\1{4,}", text.replace(" ", "")):
        return False
    words = text.split()
    return not (len(words) >= 8 and len(set(words)) / len(words) < 0.4)


def decode(audio):
    """Any audio container PyAV understands (WhatsApp sends OGG/Opus) -> 16 kHz mono float32 numpy array."""
    import av
    import numpy as np
    chunks = []
    with av.open(io.BytesIO(audio)) as container:
        resampler = av.AudioResampler(format="flt", layout="mono", rate=16000)
        for frame in container.decode(container.streams.audio[0]):
            chunks += [f.to_ndarray().reshape(-1) for f in resampler.resample(frame)]
        chunks += [f.to_ndarray().reshape(-1) for f in resampler.resample(None)]
    return np.concatenate(chunks).astype(np.float32) if chunks else np.zeros(0, dtype=np.float32)


def pad(samples, seconds=1.0):
    """Whisper is less reliable on very short clips (a single spoken number); add a little silence after them."""
    import numpy as np
    short = int(seconds * 16000) - len(samples)
    return np.concatenate([samples, np.zeros(short, dtype=np.float32)]) if short > 0 else samples


def _silence(seconds):
    import numpy as np
    return np.zeros(int(seconds * 16000), dtype=np.float32)


def _mlx(samples, lang):
    import mlx_whisper
    with _mlx_lock:
        result = mlx_whisper.transcribe(samples, path_or_hf_repo=config.STT_MLX_MODEL, language=lang,
                                        condition_on_previous_text=False, verbose=None)
    return result.get("text", "")


def _openai(audio, mime, lang):
    boundary = uuid.uuid4().hex
    fields = {"model": config.STT_MODEL, "language": lang, "response_format": "json"}
    body = b""
    for k, v in fields.items():
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    ext = "ogg" if "ogg" in mime else mime.split("/")[-1].split(";")[0]
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="voice.{ext}"\r\n'
             f"Content-Type: {mime}\r\n\r\n").encode() + audio + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        config.STT_API_BASE.rstrip("/") + "/audio/transcriptions", data=body, method="POST",
        headers={"Authorization": f"Bearer {config.STT_API_KEY}", "Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=60, context=ssl_ctx()) as r:
        return json.loads(r.read())["text"]


def _local(audio, lang):
    global _local_model
    from faster_whisper import WhisperModel  # optional dependency
    if _local_model is None:
        _local_model = WhisperModel(config.STT_LOCAL_MODEL, compute_type="int8")
    with tempfile.NamedTemporaryFile(suffix=".ogg") as f:
        f.write(audio)
        f.flush()
        segments, _ = _local_model.transcribe(f.name, language=lang)
        return " ".join(s.text for s in segments)
