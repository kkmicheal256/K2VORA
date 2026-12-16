"""Generic church identity and phone-audience language-mode foundations."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from enum import Enum
import json, os, tempfile
from pathlib import Path

@dataclass
class ChurchProfile:
    church_name: str = ""
    logo_path: str = ""
    leader_name: str = ""
    denomination: str = ""
    description: str = ""
    address: str = ""
    city: str = ""
    region: str = ""
    country: str = ""
    phone: str = ""
    email: str = ""
    website: str = ""
    service_times: str = ""

    def validate(self):
        if not self.church_name.strip():
            raise ValueError("Church or ministry name is required")
        return self

class ChurchProfileStore:
    """Stores customer-specific identity locally; no church is hard-coded."""
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> ChurchProfile:
        if not self.path.exists():
            return ChurchProfile()
        data = json.loads(self.path.read_text(encoding="utf-8"))
        allowed = ChurchProfile.__dataclass_fields__.keys()
        return ChurchProfile(**{k: str(v) for k,v in data.items() if k in allowed})

    def save(self, profile: ChurchProfile):
        profile.validate()
        payload = json.dumps(asdict(profile), ensure_ascii=False, indent=2)
        fd, temp_name = tempfile.mkstemp(prefix="church-profile-", suffix=".tmp", dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, self.path)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)
        return self.path

class AudienceLanguageMode(str, Enum):
    NO_TRANSLATION = "single_language"
    MULTILINGUAL = "multilingual_translation"

def audience_payload(original_text: str, source_language: str,
                     mode: AudienceLanguageMode, translations: dict[str, str] | None = None):
    """Build safe viewer payload; single-language mode never leaks translations."""
    original_text = original_text.strip()
    if not original_text:
        raise ValueError("Original transcript text is required")
    base = {"original_text": original_text, "source_language": source_language,
            "mode": mode.value}
    if mode == AudienceLanguageMode.NO_TRANSLATION:
        base["translations"] = {}
    else:
        base["translations"] = dict(translations or {})
    return base


@dataclass
class AudienceSettings:
    """Persistent operator choices for language handling."""
    mode: str = AudienceLanguageMode.NO_TRANSLATION.value
    source_language: str = "auto"

    def validate(self):
        if self.mode not in {item.value for item in AudienceLanguageMode}:
            raise ValueError("Unsupported audience language mode")
        if not self.source_language.strip():
            raise ValueError("Source language must be selected")
        return self


class AudienceSettingsStore:
    """Atomically persists language preferences for this K2VORA installation."""
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> AudienceSettings:
        if not self.path.exists():
            return AudienceSettings()
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return AudienceSettings(
            mode=str(data.get("mode", AudienceLanguageMode.NO_TRANSLATION.value)),
            source_language=str(data.get("source_language", "auto")),
        ).validate()

    def save(self, settings: AudienceSettings):
        settings.validate()
        payload = json.dumps(asdict(settings), ensure_ascii=False, indent=2)
        fd, temp_name = tempfile.mkstemp(prefix="audience-settings-", suffix=".tmp",
                                         dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, self.path)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)
        return self.path
