"""Speech capture and transcription adapters for K2VORA.

The core is provider-neutral and testable without a microphone or network. Optional
providers are loaded only when selected. API credentials are read from the OS keyring
or K2VORA_OPENAI_API_KEY; never store them in project settings files.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import json
import os
from pathlib import Path
import queue
import tempfile
import threading
import urllib.request
import uuid
from typing import Protocol


class VoiceProvider(str, Enum):
    OPENAI = "openai"
    VOSK = "vosk"
    FASTER_WHISPER = "faster_whisper"


# Whisper's multilingual tokenizer does not contain every language offered in
# K2VORA's manual selector (for example Luganda, Runyankole, Acholi and Ateso).
# Unsupported hints are omitted so the model can attempt automatic detection
# instead of rejecting the entire microphone segment.
WHISPER_LANGUAGE_CODES = frozenset("""
af am ar as az ba be bg bn bo br bs ca cs cy da de el en es et eu fa fi fo fr
gl gu ha haw he hi hr ht hu hy id is it ja jw ka kk km kn ko la lb ln lo lt
lv mg mi mk ml mn mr ms mt my ne nl nn no oc pa pl ps pt ro ru sa sd si sk sl
sn so sq sr su sv sw ta te tg th tk tl tr tt uk ur uz vi yi yo zh
""".split())


def whisper_language_hint(language: str | None) -> str | None:
    code = (language or "auto").strip().lower()
    return code if code in WHISPER_LANGUAGE_CODES else None


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str = "und"
    provider: str = ""
    segments: tuple[dict, ...] = ()

    def __post_init__(self):
        if not self.text.strip():
            raise ValueError("Transcription returned no speech")


class Transcriber(Protocol):
    def transcribe(self, audio_path: str | Path, language: str = "auto") -> Transcript: ...


def get_openai_api_key() -> str:
    """Resolve a key without ever writing it to K2VORA JSON settings."""
    value = os.environ.get("K2VORA_OPENAI_API_KEY", "").strip()
    if value:
        return value
    try:
        import keyring
        return (keyring.get_password("K2VORA", "openai") or "").strip()
    except Exception:
        return ""


class OpenAIWhisperTranscriber:
    """Online transcription through the OpenAI audio transcription endpoint."""
    endpoint = "https://api.openai.com/v1/audio/transcriptions"

    def __init__(self, api_key: str | None = None, model: str = "whisper-1",
                 timeout: int = 90, opener=None):
        self.api_key = (api_key if api_key is not None else get_openai_api_key()).strip()
        self.model, self.timeout = model, timeout
        self.opener = opener or urllib.request.urlopen

    def transcribe(self, audio_path: str | Path, language: str = "auto") -> Transcript:
        if not self.api_key:
            raise RuntimeError("Online transcription needs an OpenAI key in Windows Credential Manager or K2VORA_OPENAI_API_KEY.")
        path = Path(audio_path)
        if not path.is_file():
            raise FileNotFoundError(path)
        boundary = "K2VORA" + uuid.uuid4().hex
        fields = [("model", self.model), ("response_format", "verbose_json")]
        language_hint = whisper_language_hint(language)
        if language_hint:
            fields.append(("language", language_hint))
        body = bytearray()
        for name, value in fields:
            body.extend((f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n").encode())
        body.extend((f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{path.name}\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode())
        body.extend(path.read_bytes())
        body.extend(f"\r\n--{boundary}--\r\n".encode())
        request = urllib.request.Request(self.endpoint, data=bytes(body), headers={
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        })
        try:
            with self.opener(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            raise RuntimeError(f"Online speech transcription failed: {exc}") from exc
        text = str(data.get("text", "")).strip()
        detected = str(data.get("language", language if language != "auto" else "und")).lower()
        detected = {"english":"en","luganda":"lg","swahili":"sw","tajik":"tg",
                    "french":"fr","spanish":"es","arabic":"ar","portuguese":"pt",
                    "hindi":"hi","chinese":"zh","runyankole":"nyn"}.get(detected, detected)
        if not text:
            raise RuntimeError("The speech provider returned an empty transcript.")
        return Transcript(text, detected, self.model)


class VoskTranscriber:
    """Offline Vosk recognizer. Supply a downloaded, unpacked model directory."""
    def __init__(self, model_path: str | Path, sample_rate: int = 16000):
        self.model_path, self.sample_rate = Path(model_path), sample_rate

    def transcribe(self, audio_path: str | Path, language: str = "auto") -> Transcript:
        try:
            import wave
            from vosk import Model, KaldiRecognizer
        except ImportError as exc:
            raise RuntimeError("Install the optional 'vosk' package for offline Vosk recognition.") from exc
        if not self.model_path.is_dir():
            raise FileNotFoundError(f"Vosk model directory not found: {self.model_path}")
        with wave.open(str(audio_path), "rb") as wav:
            if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
                raise ValueError("Vosk requires mono, 16-bit PCM WAV audio.")
            recognizer = KaldiRecognizer(Model(str(self.model_path)), wav.getframerate())
            parts = []
            while True:
                chunk = wav.readframes(4000)
                if not chunk:
                    break
                if recognizer.AcceptWaveform(chunk):
                    result = json.loads(recognizer.Result())
                    if result.get("text"):
                        parts.append(result["text"])
            final = json.loads(recognizer.FinalResult())
            if final.get("text"):
                parts.append(final["text"])
        return Transcript(" ".join(parts), language if language != "auto" else "und", "vosk")


class FasterWhisperTranscriber:
    """Offline Whisper adapter; model is downloaded by faster-whisper on first use."""
    def __init__(self, model_size: str = "small", device: str = "cpu", compute_type: str = "int8"):
        self.model_size, self.device, self.compute_type = model_size, device, compute_type
        self._model = None

    def transcribe(self, audio_path: str | Path, language: str = "auto") -> Transcript:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError("Install faster-whisper to use the offline Whisper provider.") from exc
        if self._model is None:
            self._model = WhisperModel(self.model_size, device=self.device, compute_type=self.compute_type)
        lang = whisper_language_hint(language)
        segments, info = self._model.transcribe(str(audio_path), language=lang, vad_filter=True)
        collected = tuple({"start": s.start, "end": s.end, "text": s.text.strip()} for s in segments)
        text = " ".join(s["text"] for s in collected).strip()
        return Transcript(text, getattr(info, "language", "und") or "und", f"faster-whisper:{self.model_size}", collected)


class MicrophoneCapture:
    """Bounded, restart-safe microphone capture; drops oldest audio to preserve low latency."""
    def __init__(self, sample_rate: int = 16000, channels: int = 1, max_chunks: int = 25,
                 device=None, stream_factory=None):
        if sample_rate < 8000 or channels < 1 or max_chunks < 2:
            raise ValueError("Microphone sample rate, channels and queue size must be valid.")
        self.sample_rate, self.channels, self.max_chunks, self.device = sample_rate, channels, max_chunks, device
        self.stream_factory = stream_factory
        self._queue: queue.Queue[bytes] = queue.Queue(maxsize=max_chunks)
        self._stream = None
        self._accepting = False
        self._lock = threading.RLock()
        self.dropped_chunks = 0
        self.last_error = None

    @property
    def running(self) -> bool:
        with self._lock:
            return self._stream is not None and self._accepting

    def _discard_pending(self):
        while True:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break

    def start(self):
        with self._lock:
            if self._stream is not None:
                return
            self._discard_pending()
            self.last_error = None
            self.dropped_chunks = 0
            def callback(indata, frames, time_info, status):
                if status:
                    self.last_error = str(status)
                with self._lock:
                    if not self._accepting:
                        return
                data = bytes(indata)
                try:
                    self._queue.put_nowait(data)
                except queue.Full:
                    try:
                        self._queue.get_nowait()
                        self.dropped_chunks += 1
                    except queue.Empty:
                        pass
                    try:
                        self._queue.put_nowait(data)
                    except queue.Full:
                        self.dropped_chunks += 1
            try:
                if self.stream_factory is None:
                    import sounddevice as sd
                    factory = sd.RawInputStream
                else:
                    factory = self.stream_factory
                stream = factory(samplerate=self.sample_rate, channels=self.channels,
                                 dtype="int16", blocksize=1600, device=self.device,
                                 callback=callback)
                self._accepting = True
                stream.start()
                self._stream = stream
            except Exception as exc:
                self._accepting = False
                try:
                    if "stream" in locals():
                        stream.close()
                except Exception:
                    pass
                self._stream = None
                self.last_error = str(exc)
                raise RuntimeError(f"Microphone could not be opened: {exc}") from exc

    def read_chunk(self, timeout: float = 1.0) -> bytes:
        return self._queue.get(timeout=timeout)

    def stop(self):
        with self._lock:
            stream, self._stream = self._stream, None
            self._accepting = False
        if stream is not None:
            try:
                stream.stop()
            finally:
                stream.close()
        self._discard_pending()

def transcribe_for_audience(transcriber: Transcriber, audio_path: str | Path,
                            source_language: str = "auto", mode: str = "single_language",
                            translator=None, target_languages: list[str] | None = None) -> dict:
    """Transcribe original speech; only invoke a translator in multilingual mode."""
    transcript = transcriber.transcribe(audio_path, source_language)
    translations = {}
    if mode == "multilingual_translation":
        if translator is None:
            raise RuntimeError("Multilingual mode requires a configured translation provider.")
        translations = dict(translator.translate(transcript.text, transcript.language,
                                                   list(target_languages or [])))
    elif mode != "single_language":
        raise ValueError("Unsupported audience language mode")
    return {"original_text": transcript.text, "source_language": transcript.language,
            "mode": mode, "translations": translations, "provider": transcript.provider}



class OpenAITextTranslator:
    """Translate one transcript into independently selected audience languages."""
    endpoint = "https://api.openai.com/v1/chat/completions"

    def __init__(self, api_key: str | None = None, model: str = "gpt-4o-mini", opener=None):
        self.api_key = (api_key if api_key is not None else get_openai_api_key()).strip()
        self.model = model
        self.opener = opener or urllib.request.urlopen

    def translate(self, text: str, source_language: str, target_languages: list[str]) -> dict[str, str]:
        targets = list(dict.fromkeys(code.strip().lower() for code in target_languages if code.strip()))
        if not targets:
            return {}
        if not self.api_key:
            raise RuntimeError("Multilingual translation requires an OpenAI key saved in Windows Credential Manager.")
        if not text.strip():
            return {}
        prompt = (
            "Translate the supplied spoken church-service transcript into each requested target language. "
            "Return only a JSON object whose keys are the exact language codes and whose values are translations. "
            "Preserve Bible references, names, meaning and respectful religious wording. Do not add commentary. "
            f"Source language: {source_language}. Target language codes: {', '.join(targets)}. "
            f"Transcript: {text}"
        )
        payload = json.dumps({
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
            "temperature": 0.1,
        }).encode("utf-8")
        request = urllib.request.Request(self.endpoint, data=payload, headers={
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        })
        try:
            with self.opener(request, timeout=60) as response:
                data = json.loads(response.read().decode("utf-8"))
            content = data["choices"][0]["message"]["content"]
            decoded = json.loads(content)
            return {code: str(decoded[code]).strip() for code in targets
                    if code in decoded and str(decoded[code]).strip()}
        except Exception as exc:
            raise RuntimeError(f"Translation failed: {exc}") from exc


def detect_bible_reference(text: str) -> tuple[str, int, int] | None:
    """Detect common Bible-book names with numeric chapter:verse references."""
    import re
    books = [
        "Song of Solomon", "1 Thessalonians", "2 Thessalonians", "1 Corinthians",
        "2 Corinthians", "1 Chronicles", "2 Chronicles", "1 Samuel", "2 Samuel",
        "1 Kings", "2 Kings", "1 Timothy", "2 Timothy", "1 Peter", "2 Peter",
        "1 John", "2 John", "3 John", "1 Samuel", "2 Samuel", "Deuteronomy",
        "Lamentations", "Ecclesiastes", "Philippians", "Colossians", "Revelation",
        "Nehemiah", "Zechariah", "Zephaniah", "Habakkuk", "Malachi", "Obadiah",
        "Philemon", "Ephesians", "Galatians", "Jeremiah", "Ezekiel", "Leviticus",
        "Numbers", "Proverbs", "Song of Songs", "Genesis", "Exodus", "Joshua",
        "Judges", "Ruth", "Ezra", "Esther", "Job", "Psalms", "Psalm", "Isaiah",
        "Daniel", "Hosea", "Joel", "Amos", "Jonah", "Micah", "Nahum", "Haggai",
        "Matthew", "Mark", "Luke", "John", "Acts", "Romans", "Hebrews", "James",
        "Jude", "Revelation", "Titus", "Luke"
    ]
    alternatives = "|".join(re.escape(book) for book in sorted(set(books), key=len, reverse=True))
    match = re.search(r"\b(" + alternatives + r")\s+(\d{1,3})\s*[:.]\s*(\d{1,3})\b",
                      text, flags=re.IGNORECASE)
    if not match:
        return None
    return match.group(1).title(), int(match.group(2)), int(match.group(3))
