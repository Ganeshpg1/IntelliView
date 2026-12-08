import os
import tempfile
from faster_whisper import WhisperModel

_MODEL_CACHE = {}

def transcribe_audio(audio_bytes: bytes, model_size: str = "base") -> str:
    """Transcribe uploaded recording locally. Audio temp file is removed after transcription."""
    if model_size not in _MODEL_CACHE:
        device = os.getenv("WHISPER_DEVICE", "cpu")
        compute_type = os.getenv("WHISPER_COMPUTE_TYPE", "int8" if device == "cpu" else "float16")
        _MODEL_CACHE[model_size] = WhisperModel(model_size, device=device, compute_type=compute_type)
    suffix = ".wav"
    fd, path = tempfile.mkstemp(suffix=suffix)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(audio_bytes)
        segments, info = _MODEL_CACHE[model_size].transcribe(path, beam_size=5, vad_filter=True)
        text = " ".join(segment.text.strip() for segment in segments).strip()
        return text
    finally:
        try: os.remove(path)
        except OSError: pass
