"""Static public ministry portal and QR-code publishing assets.

This module generates a portable static site locally. It does not upload or host
anything; the configured HTTPS URL must point to a separately hosted copy.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from html import escape
import json
import os
import tempfile
from pathlib import Path
import re
import shutil
from urllib.parse import urlparse

import qrcode

from .ministry import ChurchProfile


@dataclass
class PortalSettings:
    public_portal_url: str = ""
    public_download_url: str = ""


class PortalSettingsStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> PortalSettings:
        if not self.path.exists():
            return PortalSettings()
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return PortalSettings(str(data.get("public_portal_url", "")),
                              str(data.get("public_download_url", "")))

    def save(self, settings: PortalSettings) -> Path:
        payload = json.dumps(asdict(settings), indent=2)
        fd, temporary = tempfile.mkstemp(prefix="portal-settings-", suffix=".tmp", dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        return self.path


def validate_public_url(value: str, label: str = "Public URL") -> str:
    value = value.strip()
    if not value:
        raise ValueError(f"{label} is required")
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError(f"{label} must be a valid HTTPS URL")
    if any(ch.isspace() for ch in value):
        raise ValueError(f"{label} must not contain spaces")
    return value


def _safe_filename(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip(".-")
    return value or "ministry"


def _qr(url: str, destination: Path) -> None:
    code = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M,
                         box_size=10, border=4)
    code.add_data(url)
    code.make(fit=True)
    code.make_image(fill_color="black", back_color="white").save(destination)


def generate_public_portal(profile: ChurchProfile, settings: PortalSettings,
                           output_directory: str | Path) -> dict[str, str]:
    """Create index.html, QR PNGs, and a publishing manifest in output_directory."""
    profile.validate()
    portal_url = validate_public_url(settings.public_portal_url, "Public portal URL")
    download_url = validate_public_url(settings.public_download_url, "Public download URL")
    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=True)
    assets = output / "assets"
    assets.mkdir(exist_ok=True)

    logo_markup = ""
    if profile.logo_path:
        logo_source = Path(profile.logo_path).expanduser()
        if logo_source.is_file():
            suffix = logo_source.suffix.lower()
            if suffix not in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
                raise ValueError("Logo must be PNG, JPG, WEBP or GIF")
            logo_name = "ministry-logo" + suffix
            shutil.copy2(logo_source, assets / logo_name)
            logo_markup = f'<img class="logo" src="assets/{logo_name}" alt="Ministry logo">'

    name = escape(profile.church_name)
    description = escape(profile.description)
    leader = escape(profile.leader_name)
    denomination = escape(profile.denomination)
    address = ", ".join(x for x in (profile.address, profile.city, profile.region,
                                    profile.country) if x.strip())
    address = escape(address)
    phone = re.sub(r"[^0-9+(). -]", "", profile.phone)
    email = profile.email.strip()
    website = profile.website.strip()
    contact = []
    if phone:
        contact.append(f'<a href="tel:{escape(phone, quote=True)}">{escape(phone)}</a>')
    if email and "@" in email:
        contact.append(f'<a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>')
    if website:
        parsed_website = urlparse(website)
        if parsed_website.scheme in {"https", "http"} and parsed_website.netloc:
            contact.append(f'<a rel="noopener noreferrer" href="{escape(website, quote=True)}">Website</a>')
    contact_html = " · ".join(contact)
    service_times = escape(profile.service_times)
    qr_portal = output / "portal-qr.png"
    qr_download = output / "download-qr.png"
    _qr(portal_url, qr_portal)
    _qr(download_url, qr_download)

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{description}">
<title>{name} | Ministry Portal</title>
<style>
:root{{color-scheme:light;font-family:system-ui,sans-serif;background:#f5f6f8;color:#17202a}}
*{{box-sizing:border-box}}body{{margin:0}}header{{background:#172b4d;color:white;padding:3rem 1.25rem;text-align:center}}
main{{max-width:900px;margin:2rem auto;padding:0 1rem}}.panel{{background:white;border-radius:16px;padding:1.5rem;margin:1rem 0;box-shadow:0 3px 18px #17202a12}}
.logo{{max-width:120px;max-height:120px;object-fit:contain;background:white;border-radius:12px;padding:8px}}
h1{{margin:.7rem 0}}a{{color:#1456a0}}.actions{{display:flex;gap:1rem;flex-wrap:wrap}}.actions a{{display:inline-block;padding:.8rem 1rem;background:#1456a0;color:white;border-radius:8px;text-decoration:none}}
footer{{text-align:center;color:#5d6875;padding:2rem;font-size:.9rem}}
</style>
</head>
<body>
<header>{logo_markup}<h1>{name}</h1><p>{denomination}</p></header>
<main>
<section class="panel"><h2>Welcome</h2><p>{description or "Welcome to our ministry portal."}</p>
<p>{("Led by " + leader) if leader else ""}</p><p>{address}</p><p>{("Services: " + service_times) if service_times else ""}</p>
<p>{contact_html}</p></section>
<section class="panel"><h2>Connect with us</h2><div class="actions">
<a href="{escape(download_url, quote=True)}">Download K2VORA app</a>
<a href="{escape(portal_url, quote=True)}">Open this ministry portal</a>
</div></section>
</main><footer>Ministry information supplied by {name}.</footer>
</body></html>"""
    (output / "index.html").write_text(html, encoding="utf-8")
    viewer_html = generate_audience_viewer(output)
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "ministry": asdict(profile),
        "public_portal_url": portal_url,
        "public_download_url": download_url,
        "files": ["index.html", "viewer.html", "portal-qr.png", "download-qr.png"],
        "hosting_note": "Upload this folder to an HTTPS web host. QR codes point to the configured URLs; generation does not publish or host the files."
    }
    (output / "publishing-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return {
        "portal_html": str(output / "index.html"),
        "portal_qr": str(qr_portal),
        "download_qr": str(qr_download),
        "manifest": str(output / "publishing-manifest.json"),
        "viewer_html": viewer_html,
    }



def generate_audience_viewer(output_directory: str | Path) -> str:
    """Write a responsive audience page that safely polls audience-live.json."""
    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=True)
    destination = output / "viewer.html"
    html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#101827"><title>Live Ministry Message</title>
<style>
:root{color-scheme:dark;font-family:system-ui,sans-serif;background:#101827;color:#f7f8fb}
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;padding:1.25rem}
main{width:min(900px,100%);background:#1b2940;border:1px solid #34445e;border-radius:22px;padding:clamp(1.25rem,4vw,3rem);box-shadow:0 20px 70px #0005}
.eyebrow{letter-spacing:.14em;text-transform:uppercase;color:#9fb5d4;font-size:.8rem}
#message{font-size:clamp(1.8rem,5vw,3.4rem);line-height:1.25;white-space:pre-wrap;overflow-wrap:anywhere;margin:2rem 0}
.meta{color:#b9c7da;font-size:.95rem;display:flex;gap:.7rem;flex-wrap:wrap}
#status{color:#9fd7b0;margin-top:2rem;font-size:.9rem}
.audio-controls{display:flex;gap:.65rem;flex-wrap:wrap;margin-top:1rem}
button,select{font:inherit;border-radius:9px;padding:.65rem .85rem;border:1px solid #60738f;background:#263a56;color:#fff}
button{cursor:pointer}button:focus-visible,select:focus-visible{outline:3px solid #7dd3fc;outline-offset:2px}
</style></head><body><main><div class="eyebrow">Live ministry message</div>
<div id="message" role="status" aria-live="polite">Waiting for the next message…</div>
<div class="meta"><span id="language">Language: —</span><span id="mode"></span></div>
<label for="audience-language">Listen in: </label><select id="audience-language"><option value="original">Original language</option></select>
<div class="audio-controls"><button id="speak-message" type="button">Play spoken message</button>
<button id="stop-speech" type="button">Stop audio</button></div>
<div id="updated" class="meta"></div><div id="status">Connecting to live updates…</div></main>
<script>
(() => {
  const message=document.getElementById("message"), language=document.getElementById("language");
  const mode=document.getElementById("mode"), updated=document.getElementById("updated");
  const selector=document.getElementById("audience-language");
  const status=document.getElementById("status");
  const speakButton=document.getElementById("speak-message");
  const stopButton=document.getElementById("stop-speech");
  let lastUpdated="", liveData={};
  function renderMessage() {
    const translations=liveData.translations && typeof liveData.translations==="object"?liveData.translations:{};
    const selected=selector.value;
    const translated=selected!=="original" && typeof translations[selected]==="string"?translations[selected]:"";
    message.textContent=translated || liveData.original_text || "The operator has not entered a message.";
  }
  function speakMessage() {
    const spokenText=message.textContent.trim();
    if(!spokenText) return;
    if(!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) {
      status.textContent="Spoken audio is not supported by this browser.";
      return;
    }
    window.speechSynthesis.cancel();
    const utterance=new SpeechSynthesisUtterance(spokenText);
    const languageCode=selector.value==="original"?(liveData.source_language || ""):selector.value;
    if(languageCode) {
      utterance.lang=languageCode;
      const matchingVoice=window.speechSynthesis.getVoices().find(voice=>
        voice.lang && voice.lang.toLowerCase().startsWith(languageCode.toLowerCase()));
      if(matchingVoice) utterance.voice=matchingVoice;
    }
    utterance.onerror=()=>{status.textContent="The selected language may not have a speech voice installed on this device.";};
    window.speechSynthesis.speak(utterance);
    status.textContent="Playing spoken message using this device's available speech voice.";
  }
  function stopSpeech() {
    if("speechSynthesis" in window) window.speechSynthesis.cancel();
    status.textContent="Audio stopped.";
  }
  speakButton.addEventListener("click",speakMessage);
  stopButton.addEventListener("click",stopSpeech);
  selector.addEventListener("change",()=>{stopSpeech();renderMessage();});
  async function refresh() {
    try {
      const response=await fetch("audience-live.json?ts="+Date.now(),{cache:"no-store"});
      if(!response.ok) throw new Error("No live message has been published yet.");
      const data=await response.json();
      if(!data || typeof data!=="object" || typeof data.original_text!=="string")
        throw new Error("The live message file has an invalid format.");
      const stamp=typeof data.updated_at==="string"?data.updated_at:"";
      if(stamp!==lastUpdated) {
        liveData=data;
        const previous=selector.value;
        selector.replaceChildren();
        const originalOption=document.createElement("option");
        originalOption.value="original"; originalOption.textContent="Original language";
        selector.appendChild(originalOption);
        const translations=data.mode==="multilingual_translation" && data.translations &&
          typeof data.translations==="object"?data.translations:{};
        Object.keys(translations).sort().forEach(code=>{
          if(typeof translations[code]!=="string") return;
          const option=document.createElement("option");
          option.value=code; option.textContent=code.toUpperCase();
          selector.appendChild(option);
        });
        selector.value=[...selector.options].some(option=>option.value===previous)?previous:"original";
        renderMessage();
        selector.hidden=selector.options.length<2;
        language.textContent="Original language: "+(typeof data.source_language==="string"?data.source_language:"unspecified");
        mode.textContent=data.mode==="single_language"?"Single language · translations off":
          (data.mode==="multilingual_translation"?"Multilingual mode":"Language mode");
        updated.textContent=stamp?"Updated: "+stamp:""; lastUpdated=stamp;
      }
      status.textContent="Live updates connected · checking every 3 seconds";
    } catch(error) { status.textContent=error && error.message?error.message:"Live updates temporarily unavailable."; }
  }
  refresh(); window.setInterval(refresh,3000);
})();
</script></body></html>"""
    destination.write_text(html, encoding="utf-8")
    return str(destination)


def publish_audience_update(output_directory: str | Path, original_text: str,
                            source_language: str, mode: str,
                            translations: dict[str, str] | None = None) -> str:
    """Atomically write operator-supplied text for a separately hosted audience viewer.

    This publishes text only; it does not perform speech recognition or translation.
    """
    from .ministry import AudienceLanguageMode, audience_payload
    try:
        selected_mode = AudienceLanguageMode(mode)
    except ValueError as exc:
        raise ValueError("Unsupported audience language mode") from exc
    payload = audience_payload(original_text, source_language, selected_mode, translations)
    payload["updated_at"] = datetime.now(timezone.utc).isoformat()
    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=True)
    destination = output / "audience-live.json"
    fd, temporary = tempfile.mkstemp(prefix="audience-live-", suffix=".tmp", dir=output)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return str(destination)
