# K2VORA Bible & Live Ministry Studio

Windows 10 development build. Python 3.11+ (64-bit) is recommended.

Owner: Kukkiriza.Micheal  
Company / Developer: KK Vision Studios

## Start
1. Install Python 3.11+ (64-bit).
2. Install FFmpeg and add its `bin` folder to Windows PATH.
3. Extract this folder.
4. Double-click `run_k2vora.bat`.
5. The launcher creates a virtual environment and installs the required packages.

The local database is stored at `%USERPROFILE%\\K2VORA\\studio.db`. If the previous `%APPDATA%\\K2VORA\\data\\k2vora.sqlite3` database exists, it is copied forward and migrated with a pre-migration backup.

## Implemented in this source tree
- TajiCast-inspired Bible operator workspace with live transcript, operator preview, audience-output preview, service queue, Bible search, recent reference detections, Auto/Manual detection mode and Main/Alt/Dual Scripture routing controls.
- SQLite Bible library with CSV, JSON, USFM/SFM and ZIP-of-USFM import, search, edition selection and reference lookup.
- Local song/lyrics storage and lyrics projection, service planning, SQLite database backup and integrity-checked restore.
- OpenCV camera discovery and up to 16 device indices; connect one or all detected cameras and switch the selected camera to programme.
- Shared programme compositor for camera/media background and transparent graphics overlays.
- Built-in visual graphics gallery with 12 editable ministry template layouts, logo/photo placement, 1920×1080 PNG export, live lower thirds and moving ticker.
- Local media library; image/video can be sent to the programme compositor, with optional audio decoded into the live mixer.
- Independent fullscreen display windows with per-display routes for programme, clean video, graphics, two Bible editions, combined dual-language scripture, lyrics, auxiliary video or black.
- Separate auxiliary video playback that does not replace the main programme background.
- Audio device discovery, test tone and multi-input monitor/programme buses with gain/mute/pan/master control; the live programme encoder accepts the mixed audio when the mixer is started first.
- FFmpeg raw-frame RTMP output and local audio/video recording with a recordings archive, plus file-source RTMP streaming and file-source recording.
- Offline audio-file and live-microphone transcription using the Vosk engine installed by the launcher plus a compatible downloaded language model, plus optional Argos offline translation of saved text and live-recognized segments for installed language pairs.

## Required external components
- FFmpeg/FFprobe: streaming, recording and media metadata.
- Windows camera drivers and compatible capture hardware.
- `sounddevice` with a working Windows audio backend for audio monitoring/mixing.
- Vosk plus a compatible language model for offline transcription, and Argos Translate plus installed language pairs for offline translation. K2VORA does not claim a model exists for every listed language; Luganda and other local-language accuracy requires real-speaker testing.

## Rights and performance
No copyrighted Bible text or speech model is bundled. Import only Bible editions and model files you are licensed to use. Source video is fitted/downscaled into the current programme canvas; do not assume the computer can decode 8K smoothly. Actual simultaneous camera count, encoding performance and audio stability depend on the laptop, GPU, drivers, capture devices and USB bandwidth.

Complete the physical Windows acceptance checklist in `docs/HARDWARE_ACCEPTANCE_CHECKLIST.md` before a public service. See `docs/BIBLE_SOURCES.md` for verified source pages and licensing notes. See `docs/KNOWN_LIMITATIONS.md`, `docs/INSTALLATION.md`, `docs/USER_MANUAL.md`, `docs/TROUBLESHOOTING.md` and `docs/TEST_REPORT.md` before any live use. A Windows hardware acceptance test is still required.


## Operator layout update

The Bible operator and camera control room now use proportional broadcast-style panels, equal Preview/Programme monitor sizing, 16-camera multiview, a top-bar Settings entry point, camera capture format preferences and a live lyrics Size control. See `docs/TAJICAST_STYLE_UPDATE.md` for the exact scope and verification boundary.


## Online and offline speech recognition

The Voice & Language Studio offers two explicit microphone providers:

- **Offline · Vosk** — microphone audio is processed locally. Install the Vosk engine and import a compatible language model ZIP.
- **Online · OpenAI transcription** — the default Realtime option streams microphone audio continuously using `gpt-live-transcribe`; the older five-second `gpt-transcribe` segmented mode remains selectable. Internet access and a separately billed API account are required. The API key is stored in the Windows credential vault through the optional `keyring` package, not in the project database or QSettings. The environment variable `K2VORA_OPENAI_API_KEY` may also be used.

The default online speech mode now uses a persistent realtime WebSocket session; the legacy segmented mode is still available. Latency depends on network quality and provider response. Luganda recognition has not been validated; only use provider-supported language hints. Bible-reference parsing is a separate step and does not guarantee that every spoken reference will be detected.


## Professional Settings Centre update

The Settings workspace now includes searchable navigation, dedicated studio configuration categories, a Save Settings action, and a confirmation-protected Restore Supported Defaults action. Supported preferences include appearance density, scripture auto-detection and page line count, output preferences, and camera capture preferences. Automatic scripture detection now persists between launches. Restore defaults does not delete Bible/song/service data, media, backups or credential-vault entries. See `docs/SETTINGS_CENTRE_UPDATE_2026-12-13.md` for implemented scope and limitations.

## Multilingual foundation (13 December 2026)

- Core workspace and primary tab navigation can be switched between English, Luganda and Kiswahili. Detailed controls and help text are not yet fully localized.
- Bible editions can be assigned a language label in Settings → Bible translations. This records edition metadata; it does not translate or alter imported verse text.
- Online speech recognition accepts multiple provider language hints (comma-separated ISO codes), or no hints for automatic language identification. The app displays language codes returned by the provider. The current online provider does not publish one fixed supported-language total in its current guide; unsupported hints can be rejected.
- Online text translation is available through the Responses API using the operator's existing API credential. The model name is editable. Offline translation remains available through installed Argos language pairs.
- Luganda is available as an interface and Bible-edition language label and as an online translation target. Luganda speech-recognition accuracy has not been verified and is not claimed as supported by the transcription provider.
- Live online speech remains short-segment based; online translation is currently a manual transcript action, not continuous simultaneous translation.

See `docs/MULTILINGUAL_UPDATE_2026-12-13.md` for implementation and test boundaries.


## Sermon intelligence and automatic speech fallback — 13 December 2026

- Online microphone transcription now attempts the configured OpenAI provider first and can fall back segment-by-segment to the selected installed Vosk model when an online segment fails. Fallback transcripts continue through the same transcript and Bible-reference workflow. The fallback model must be installed and selected; if Vosk is unavailable, K2VORA reports that fallback could not be enabled.
- Voice & Language Studio now includes sermon analysis. With a saved API key, K2VORA requests AI-generated sermon classification, central message, summary, main points, themes, applications, memorable statements and explicitly spoken Bible references. The prompt instructs the model not to invent references and to flag uncertainty.
- If online analysis is unavailable or no API key is configured, K2VORA provides a clearly labelled offline keyword-based theme classification and transcript excerpt. This offline mode is not semantic AI understanding.
- Online AI analysis sends the transcript to the configured provider and may incur API charges. Review generated notes and all scripture references before public projection or doctrinal use.


## Phase 4 — Realtime live captions

The online Voice & Language Studio now defaults to a persistent `gpt-live-transcribe` Realtime session. It streams mono 24 kHz PCM audio continuously, shows transcript deltas in a live-caption panel, and finalizes phrases using local silence detection. The previous five-second segmented transcription mode remains selectable as a legacy option. English and Kiswahili are the default online language hints; Luganda recognition is not yet verified.

Install the updated dependencies with `pip install -r requirements.txt`. The realtime online mode requires internet access, a configured OpenAI API key, and a billable API account. Offline Vosk fallback still requires a compatible local model. See `docs/REALTIME_SPEECH_PHASE4_2026-12-13.md` for the exact setup and a fair side-by-side latency test procedure. K2VORA has not yet been benchmarked against TajiCast on the same microphone and computer, so no speed superiority is claimed.


## Phase 5.1 Windows installer repair
The launcher now detects and rebuilds a damaged project-local `.venv`, stops on installation errors, and verifies the `k2vora` package before startup. If needed, run `repair_k2vora_environment.bat` to reset only `.venv`; the database and user files under `%USERPROFILE%\K2VORA` are preserved. See `docs/PHASE5_1_WINDOWS_INSTALLER_REPAIR.md`.

## TajiCast-style operator workflow — 14 December 2026

The Lyrics workspace now provides an ordered, locally persistent service Set List beside separate Program Preview and Live Display monitors. Operators can search and save songs, add/remove/reorder the set list, navigate individual lyric slides, and explicitly TAKE or CLEAR the live lyrics output. Preview edits do not replace the slide already sent live; a new TAKE is required. The set list is stored in this computer's K2VORA preferences and refers to songs in the local studio database. See `docs/TAJICAST_OPERATOR_WORKFLOW_UPGRADE_2026-12-14.md` for the workflow and verification limits.

**Built-in microphone workflow:** Start and stop continuous speech recognition directly from the Bible Operator's Live Transcript panel. The Windows system-default microphone is the default input; online recognition needs an API key and internet, while offline recognition needs a Vosk language model. See `docs/BUILT_IN_MIC_BIBLE_OPERATOR_UPDATE_2026-12-14.md`.


## Tajik speech recognition update

Voice & Recognition Settings now includes Online, Offline Tajik Whisper and Offline Vosk modes. The Tajik offline installer downloads a dedicated Whisper-small Tajik model and installs its CPU runtime on the Windows PC. For online Tajik, use automatic language identification (leave language hints blank). See `docs/TAJIK_VOICE_RECOGNITION.md`.

## Bible Library one-tap downloads

Open BIBLE OPERATOR → expand LIBRARY MANAGEMENT and use **DOWNLOAD KJV** or **DOWNLOAD LUGANDA**. K2VORA downloads the official USFM package, verifies it, imports the verses into the local Bible database, and preserves a licence/provenance note. See `docs/BIBLE_LIBRARY_DOWNLOADS.md` for source and licensing details. NKJV/NIV/NLT and other copyrighted editions require authorized access and are not included in these downloads.

## Unified Director Workspace

Open **MORE TOOLS → DIRECTOR WORKSPACE** for the cue-based operator flow **DETECT → SUGGEST → PREVIEW → TAKE LIVE**. Detected Bible references appear as suggestions only. The operator must preview each cue and confirm TAKE before it is sent to the relevant output. Camera, video/image, Bible, lyrics and graphics cues are supported. See `docs/DIRECTOR_WORKSPACE_UPDATE_2026-12-14.md` for the workflow and hardware acceptance limits.

## Bundled offline Bible editions and multilingual sermon matching

This build includes five Bible USFM archives in `assets/bibles` (KJV, WEB, WEB Updated, WEB British and Biblica Open Luganda Contemporary Bible 2014). On first launch, the existing startup import routine makes these editions available in the local Bible database. The Luganda edition is CC BY-SA; see `LICENSES_AND_ATTRIBUTIONS.md` and `assets/bibles/README_AND_LICENCES.md`. BSB is not included. The multilingual semantic retrieval upgrade adds English/Kiswahili/Luganda concept matching and cautious vocabulary hints; it does not guarantee transcription or translation accuracy. See `docs/MULTILINGUAL_SEMANTIC_RETRIEVAL_PHASE3_2026-12-14.md`.


Smart Church Events & Calendar: locally manage services, meetings, conferences and outreach dates, track event status, search schedules and export a calendar CSV.


## Phone audience language selector — Phase 35

Voice & Language Studio now includes a local-network phone audience service. Start it, scan the QR code (or open its displayed URL) on phones connected to the same church Wi-Fi, and let each viewer choose an individual target language. The operator chooses automatic or manual source language and checks which target languages to offer. A compatible HTTPS/HTTP video embed URL can be added to show the existing stream above the captions. The QR can be saved as a PNG for use in Graphics Studio or Media & Playout.

This is currently a LAN-based translated-caption companion page. A phone can read captions aloud only if it has a matching browser/device voice. It does not yet create server-side translated audio or provide a public internet relay for remote viewers. Every language pair requires a working installed translation model or configured online provider; the presence of a language in the selector is not a guarantee of translation quality or availability. See `docs/PHONE_AUDIENCE_MULTILINGUAL_PHASE35_2026-12-15.md`.

### Phase 50 microphone recovery

During a live session, K2VORA now reports microphone/recognition health. If the stream or provider reports an error, check the selected Windows input and engine, then use **RETRY MICROPHONE**. The app does not restart continuously on its own, and finalized phrases captured before the retry are retained for the benchmark.


## Phase 51 — Live session continuity and crash recovery

Finalized live microphone phrases are written to an atomic, local JSON recovery journal under `%USERPROFILE%\\K2VORA\\data`. The AI Voice workspace provides Restore and Discard controls. Restoring puts the saved transcript back into the review/benchmark area only; it does not publish or translate it automatically. Partial recognition hypotheses are never journaled. A successful benchmark save or an explicit session clear removes the recovery journal.

### Saved preaching session history (Phase 52)
Completed microphone sessions with recognized text are stored locally under `%USERPROFILE%\\K2VORA\\sessions`. In AI VOICE, use **SAVED PREACHING SESSION HISTORY** to reopen a transcript or export it as TXT or JSON. Reopening only loads text for operator review; it does not publish or broadcast it.

## Phase 53 — Live scripture detection

The live preacher assistant distinguishes explicit references recognized in the transcript from thematic Bible suggestions. Direct references are looked up in locally imported Bible editions, including complete verse ranges where every verse is available. Results are labelled for operator review and can be added to the Director preview queue; they are never auto-projected. This feature operates on recognized text, so recognition quality and imported Bible coverage determine results.

### Phase 54 — Multilingual Bible reference recognition

K2VORA now recognizes additional Kiswahili and selected Luganda Bible-book names in recognized transcript text and normalizes them to canonical book names for local Bible lookup. Numbered epistle aliases are supported where the spoken ordinal is explicit; ambiguous bare names are not guessed. This extends text parsing and does not guarantee that every speech-recognition provider supports every language. See `TEST_BUILD_NOTES.md` and `RELEASE_STATUS.md` for validation limits.

### Phase 55 audience language modes
In Voice & Language Studio → Phone Audience, choose **Multilingual translation** for independent per-phone target languages, or **No translation · Single language** to deliver the original recognized words to every phone and suppress translated text/audio delivery. The operator can switch back at any time. Translation coverage remains dependent on installed/offline models or configured online providers; the current audience server is for the local network.

### Phase 56 phone voice controls
Phone viewers can inspect installed browser speech voices, choose an available voice, and see when their selected language has no matching voice. Read-aloud is generated locally by the viewer's phone/browser; it is not a dedicated broadcast audio stream. For original service audio, configure a compatible live video/audio player URL. Single-language mode suppresses translated read-aloud.

### Phase 57: translated phone-audience audio

The LAN phone audience can receive server-synthesized translated WAV phrases when the desktop computer has `pyttsx3` and a matching installed voice. Phones select their own language and fetch that language's audio. If a matching server voice is unavailable, translated captions remain available and the phone's own speech voice can be used as a fallback. No Translation mode disables and clears translated audio. This is phrase-based LAN delivery, not yet a public-internet or continuous simultaneous-interpretation service; see `docs/PHONE_AUDIENCE_SERVER_AUDIO_PHASE57.md`.

## Church digital ministry portal — Combined Phases 58–62

The QR code now opens the **church ministry home**, not only the language selector. Visitors can navigate to the live service, join the per-phone language/caption/audio page, browse sermons, view posters/media, and find church information and social links. The home page is served by K2VORA's phone audience service.

In Voice & Language Studio → Phone Audience:
- Start **CHURCH PORTAL** and display/save its QR code.
- Use **EDIT CHURCH PROFILE / SERMONS / POSTERS** to edit `portal.json`.
- Put sermon files in `%USERPROFILE%\\K2VORA\\ministry_portal\\sermons` and posters/media in `%USERPROFILE%\\K2VORA\\ministry_portal\\media`; list each public file in the matching `sermons` or `media` array in `portal.json`.
- Use **TEST PORTAL CONNECTION** to check the configured portal URL and service health.
- The translated audio transport now buffers phrases in order per language, with bounded queues and observable queue/drop metrics. No Translation clears queued translated audio.

The service works on the church LAN by default. To let people join from outside the church, configure a real domain and HTTPS reverse proxy/tunnel, then set the **Public HTTPS website URL**. This desktop package does not buy a domain, create cloud hosting, issue TLS certificates or provision a tunnel. Keep the public endpoint HTTPS-only and do not expose the local HTTP port directly to the internet. See `docs/PHASE58_62_MINISTRY_PLATFORM_2026-12-15.md`.

### Phase 63 — installable phone portal

The church portal now includes a PWA manifest, app icons, service-worker shell caching and an offline information page. On a publicly hosted HTTPS portal, supported phone browsers can offer **Add to Home Screen / Install**. This is still a web app, not a native Play Store or App Store release. Live video, captions, translated audio and uncached media still require an internet connection. See `docs/PHASE63_PWA_MOBILE_INSTALL_2026-12-15.md` for deployment limitations and streaming notes.

## Generic church identity setup (Phase 64)
K2VORA is not pre-branded for any church. On first launch, the church identity wizard asks the operator to enter their own church/ministry name, logo, pastor/leader, denomination, address, city/region/country, contact details, service times, website and social links. The wizard can be reopened from Phone Audience → **SET UP / EDIT CHURCH IDENTITY**. The public portal and its QR destination use the saved profile; the QR itself points to the portal URL, so changing church branding does not require a new QR code. See `docs/PHASE64_GENERIC_CHURCH_IDENTITY_ONBOARDING_2026-12-15.md`.

## Multi-platform live output (Phase 65)

K2VORA remains the software brand; each customer configures their own church identity in the church portal setup. In **Streaming & Recording → Multi-platform destinations**, paste one complete RTMP/RTMPS destination per line. K2VORA fans the same programme output to all configured destinations and can record locally at the same time. Obtain each server URL and stream key from the platform's own live producer. Keys are used for the current session and are not saved in broadcast profiles. A valid-looking RTMP URL does not prove that a platform account is eligible or that the platform has accepted the broadcast. TikTok LIVE access and stream-key availability vary by account and region.

## Phase 67 — Windows installer and update centre

See `docs/PHASE67_WINDOWS_INSTALLER_UPDATES_2026-12-15.md`. On a Windows 10/11 64-bit build machine with project dependencies and Inno Setup 6 installed, run `build_windows_installer.bat` to create the frozen application and setup executable. Configure an HTTPS JSON update manifest in **Network & Distribution → K2VORA Software Updates** to enable manual release checks. The update manifest and installer must be hosted by your own public HTTPS download provider; K2VORA does not provision hosting.

## Phase 68 — Open workspace and accessibility
The desktop UI now wraps department pages in resizable scroll viewports, uses a more readable shared body text scale, gives live detected words and editable text areas more room, and exposes custom accent/text/background/panel colours in Settings → Appearance. Colour choices are saved locally and can be reset. See `docs/PHASE68_OPEN_WORKSPACE_ACCESSIBILITY_2026-12-15.md` for implementation and Windows acceptance boundaries.
