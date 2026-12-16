# K2VORA desktop test build

This package contains the K2VORA Bible & Live Ministry Studio application and its source-level automated tests.

## Conversational voice update

The Voice & Language Studio now includes a conversational voice interface with an animated listening/thinking/speaking orb, spoken replies, a text fallback, and selectable TTS voices. See `docs/CONVERSATIONAL_VOICE_UPDATE.md` for setup and limitations. Online AI conversation requires the operator's own OpenAI API key, internet access and provider billing; it is not bundled.

## Verified in the build environment

- Python source compilation: passed.
- Automated test suite: 117 tests passed.
- ZIP integrity: checked after packaging.
- Persistent top department toolbar: updated to be the visible department navigation; the duplicate VOICE shortcut was removed.
- Conversational voice assistant: added the animated dialogue interface, online assistant responses, natural speech playback, text fallback and selectable TTS voice.
- Department shortcuts: BIBLE, LYRICS, PRESENTATIONS, VOICE, AUDIO, CAMERAS, MEDIA and STREAM are wired to their corresponding workspaces.

## What this does not prove

The build environment used to prepare this archive does not have PySide6 installed, and it is not a Windows desktop session. The actual Qt window, audio devices, cameras, projector outputs, streaming services and microphone recognition have therefore not been live-tested here. The application should be treated as a test build until it has been opened and exercised on the target Windows computer.

Some integrations require operator setup (for example, an online speech provider credential, an offline speech model, FFmpeg, camera/microphone hardware, Bible text files, and streaming credentials). Phone remote pairing is not implemented in this build.

## Windows test

1. Extract the entire `K2VORA` folder to a short path such as `C:\K2VORA-Test`.
2. Open the extracted folder and double-click `run_k2vora.bat`.
3. Allow the launcher to create its Python environment and install the listed dependencies. This requires internet access on first setup.
4. If startup fails, keep the console open and share `%USERPROFILE%\K2VORA\logs\startup.log`.
5. Test each department from the top toolbar. Connect actual microphones/cameras and configure outputs before relying on live production.

## Automated tests

From the extracted project folder, run:

```bat
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Free-position design canvas update
- Added a separate manual 16:9 Free Design Canvas to Graphics Studio.
- Operators can add and freely drag text and images, edit text directly, choose fonts/sizes and text colours, choose a photographic background, duplicate/delete objects, change object stacking order, save/reopen editable projects (including image assets), and export 1920×1080 PNG slides.
- This is an initial functional editor foundation; resize handles, multi-slide deck management, undo/redo, transitions, and live slide-deck playout remain future work. The canvas has not been visually/hardware-tested on Windows in this build environment.


## Adaptive preacher voice detection refinement
- Added a dedicated adaptive voice-activity detector with room-noise tracking, a two-frame attack, separate start/hold thresholds and controlled release.
- Added DC-bias-corrected RMS measurement and extended audio pre-roll to 300 ms.
- Improved overload recovery by dropping stale queued audio and retaining the newest microphone frame.
- Added automated tests for transient rejection, sustained quiet speech, room-noise adaptation and the live audio commit path.
- Verification: 117 automated tests passed and Python source compilation passed. Real Windows microphone, PA/music bleed, and live preacher tests remain outstanding.

## Batch 1 — presentation playback and independent programme layers
- Added a slideshow controller with start/stop, timed advancement, optional looping, previous/next navigation, empty-deck handling and a deterministic tick interface.
- Added Graphics Studio controls to load multiple still-image slides, choose the interval, start continuous looping playback and stop playback. Stopping restores the background that was active before the slideshow began.
- Split programme composition into independent background, live-video, lower-third and scripture layers. The documented render order is background → live video → lower third → scripture → ticker. The legacy `set_overlay()` method remains as a lower-third compatibility alias.
- Added automated coverage for layer independence/order, slideshow looping, stop behaviour, empty decks and non-looping end conditions.
- Verification for this source update: `python -m compileall -q k2vora tests` passed; `python -m unittest discover -s tests -q` passed (122 tests).
- Desktop limitation: PySide6 is not installed in the build environment, so the Qt window and new Graphics Studio controls could not be launched or visually exercised here. Actual Windows UI testing remains a required release check. Still-image slides are supported in this batch; animated GIF/video backgrounds, slide transitions, editor resize handles, undo/redo and a full multi-slide editable deck are not claimed as completed.

## Phases 5 and 6 — realtime and projector captions
- Reduced the default realtime silence commit window to 350 ms while retaining persistent Realtime streaming, 50 ms frames, adaptive VAD, pre-roll and Vosk fallback.
- Added a dedicated LIVE CAPTIONS projector route that overlays partial and completed live captions on the programme picture.
- Added persisted controls for caption enable/disable, font size and completed-phrase hold duration.
- Verification: compileall passed; 127 automated tests passed. Desktop/projector/microphone/provider acceptance remains required on Windows.

## Phase 47 — Desktop Language Performance Dashboard

- Added the measured language/engine performance dashboard directly to the AI Voice workspace.
- Added a language filter, refresh action, benchmark summary metrics (word accuracy, WER, CER, mean processing time), and local history location.
- The UI explicitly labels empty benchmark history as NOT TESTED and does not infer language support from catalogue membership.
- Results are read from `%USERPROFILE%\\K2VORA\\data\\language_performance.json` (via `Path.home()`).
- Validation: `python -m py_compile k2vora/app.py k2vora/language_performance.py`; `python -m pytest -q` — 308 passed.
- Windows/PySide6 GUI launch and physical microphone testing remain required on the target computer.

## Phase 48 — Real transcription benchmark capture

- Added an operator reference-transcript field and `SCORE & SAVE LAST TRANSCRIPTION` action to the measured language-performance panel.
- Successful audio-file transcription now records the engine/model, detected or explicitly selected language when available, and measured processing duration for the current run.
- Scoring requires both the recognized hypothesis and an operator-supplied reference transcript. It persists measured WER, word accuracy, and CER through `LanguagePerformanceDashboard`, then refreshes the dashboard.
- If the language is unknown, K2VORA refuses to label the result rather than guessing. Live microphone sessions are not yet scored as timed benchmarks.

## Phase 49 — Live Microphone Benchmarking

- Added `LiveMicrophoneBenchmarkBuffer` to collect only finalized microphone recognition phrases, track the selected/detected engine and language, and measure elapsed listening-session time.
- Integrated the buffer into the existing Start Listening / Stop Listening workflow. Stopping a live session places its captured finalized transcript into the recognition result field and records the engine/language/duration metadata for scoring.
- The existing operator reference-transcript field now supports both audio-file and live-microphone sessions. A live result is not scored automatically: the operator must enter the exact reference words and explicitly choose SCORE & SAVE LAST RECOGNITION.
- Empty sessions do not create benchmark evidence. Partial hypotheses are excluded. Language remains unknown if the recognizer and operator have not provided a supported code; the scorer continues to require a language code and a reference transcript.
- Added unit tests for phrase accumulation, language updates, elapsed-time capture, empty-phrase rejection and safe finish behavior.
- Validation: `python -m py_compile k2vora/app.py k2vora/language_performance.py`; `python -m pytest -q` — 310 passed.
- Windows/PySide6 GUI launch, microphone permission, real-device audio capture and live provider testing remain required on the target computer.

## Phase 50 — Live microphone reliability and recovery

- Added a microphone health monitor for listening, degraded, error and stopped states.
- Recognition/provider errors and input overflow/status warnings are surfaced in the operator UI with warning/error counters.
- Added an explicit RETRY MICROPHONE control; no automatic restart loop is used.
- Retry stops the prior stream, reopens the currently selected recognizer/input, and preserves finalized phrases already collected for the current benchmark, including the original session start time.
- Initial microphone startup failures now enable the retry control after the operator checks the device/engine.
- Partial hypotheses remain excluded from benchmark scoring; already finalized speech is retained.
- Added five focused recovery-monitor tests.
- Validation: `python -m py_compile k2vora/app.py k2vora/speech.py`; `python -m pytest -q`.
- Hardware limitation: a physical Windows microphone reconnect/driver failure cannot be simulated by this automated test environment; verify on the target Windows PC.


## Phase 51 — Live Session Continuity & Recovery

- Added `k2vora/session_journal.py` with atomic temp-file replacement, fsync, bounded phrase count/length, corrupt-file tolerance, and explicit clear.
- Connected every finalized live microphone phrase to the journal; partial hypotheses are excluded.
- Persisted engine, detected language, stopped/listening state, and elapsed session time.
- Added AI Voice workspace Restore and Discard controls. Restore returns the transcript to the review and benchmark workflow only; it does not publish to viewers.
- Successful benchmark save and explicit Clear Speech Session remove the recovery journal.
- Added five focused unit tests.
- Validation: `python -m pytest -q` — 320 passed; `python -m py_compile k2vora/app.py k2vora/session_journal.py` passed.
- Not verified in this environment: launching the PySide6 GUI on Windows, forced process termination during recording, and physical microphone reconnection.

## Phase 52 — Live preaching transcript management

- Added `SessionArchive`, a bounded local archive of completed microphone-session transcripts with independent session IDs, timestamps, language/engine metadata and elapsed duration.
- Completed microphone sessions with finalized transcript text are automatically archived separately from the crash-recovery journal.
- Added a session-history list to the AI Voice workspace with refresh, reopen and export actions. Reopening places the transcript in the editor for review; it does not publish it.
- Added UTF-8 plain-text and JSON export with session metadata. Invalid IDs and corrupt archive entries are safely rejected/skipped.
- Initialized the Phase 51 recovery journal in the Studio constructor so the recovery and continuity controls have an explicit local persistence path.
- Archive location: `%USERPROFILE%\\K2VORA\\sessions`; crash-recovery journal: `%USERPROFILE%\\K2VORA\\data\\live_session_recovery.json`.
- Validation: `python -m py_compile k2vora/app.py k2vora/session_archive.py k2vora/session_journal.py`; `python -m pytest -q` — 325 passed.
- Windows/PySide6 GUI launch, physical microphone session, archive reopen and export acceptance remain required on the target computer.

## Phase 53 — Live explicit scripture detection and local verse resolution

- Connected the live preacher assistant to the existing explicit spoken-reference parser. Recognized sermon text is now checked for direct citations and verse ranges as well as separate thematic candidates.
- Added `k2vora/scripture_detection.py` to resolve explicit references only against locally imported Bible editions. It does not fabricate verse text; unavailable references and incomplete verse ranges are omitted.
- Live suggestions now label direct spoken citations as **EXPLICITLY SPOKEN**, while thematic retrieval remains separately labelled as a possible match.
- Selecting either type adds a cue to the Director preview queue only. Verse ranges are preserved in the cue; nothing is automatically projected or broadcast.
- Added five focused tests for single-verse resolution, complete ranges, missing range verses, absent editions and empty input.
- Validation: `python -m py_compile k2vora/app.py k2vora/scripture_detection.py`; `python -m pytest -q` — 330 passed.
- Windows/PySide6 GUI and real microphone acceptance remain outstanding. Recognition accuracy depends on the speech engine and the Bible editions actually imported.

## Phase 54 — Multilingual Bible book and spoken-reference recognition

- Expanded the speech transcript reference parser with additional Kiswahili book-name forms and numbered epistle names, including common ordinal constructions.
- Added Luganda book-name variants for Yokaana and selected numbered New Testament epistles; ambiguous bare book names are deliberately not mapped to numbered books.
- Reused the existing chapter/verse number-word parser for English, Kiswahili and Luganda; the new tests cover spoken phrases, numeric references and verse ranges.
- Canonical output remains the standard Bible book name used by the imported USFM/SQLite Bible library, so lookup and display versions do not need separate localized book keys.
- Language-name aliases improve text parsing only. They do not claim that a configured ASR engine can recognize every language or dialect; real microphone testing is still required.
- Validation: `python -m py_compile k2vora/*.py`; `python -m pytest -q` — 336 passed.
- Not verified: Windows/PySide6 GUI launch, live Luganda/Kiswahili recognition quality, and end-to-end church service use.

## Phase 55 — Bible translation and audience language mode matching
- Added an explicit audience mode selector: Multilingual translation or No translation / Single language.
- In single-language mode, the phone hub returns the original recognized phrase for every phone regardless of its selected language, clears cached translations, and rejects later translated payloads while the mode remains active.
- Disabled automatic offline live translation when switching to single-language mode; invalidated in-flight translation results so stale translated phrases cannot overwrite the original-language stream.
- The phone viewer labels single-language delivery and blocks its translated-caption speech-synthesis path in that mode. Returning to multilingual mode restores independent per-phone target delivery.
- Validation: Python compilation passed; full suite passed (339 tests); three new Phase55 tests cover original-language delivery, switching back, cache clearing and invalid modes.
- Limitations: this phase controls caption/text delivery. It does not provide a global internet relay or translate/synthesize every listed language. The current phone service is LAN-based; recognition and translation pair coverage still depend on configured engines/providers.

## Phase 56 — Phone Audience Voice Availability & Read-Aloud Controls (2026-12-15)
- Added a phone-viewer voice selector populated from the actual browser/device speech-synthesis voice list.
- Added per-language voice availability feedback, automatic language matching, and manual installed-voice selection.
- Added explicit fallback messaging when a browser has no speech synthesis or no matching installed voice; captions remain usable.
- Kept translated read-aloud disabled in No translation / Single language mode.
- Clarified in the viewer that read-aloud uses local phone/browser voices and is not a separate broadcast audio channel. Original service audio still requires the embedded church stream/player.
- Validation: `python -m py_compile k2vora/phone_translation.py k2vora/app.py`; `python -m pytest -q` — 341 passed.
- Limitation: this phase does not implement server-side TTS, audio transcoding, or a low-latency multilingual audio stream. Voice availability and pronunciation depend on each phone/browser.

## Phase 57 — Phone Audience Server-Side Translated Audio

- Added `k2vora/phone_audio.py` with optional local-voice synthesis, strict language-locale matching, bounded temporary WAV generation, and clear errors when a matching voice is unavailable.
- Extended `PhoneTranslationHub` with a per-language short-lived audio payload and `/api/audio` endpoint. Audio is served with a sequence header; the state JSON never exposes binary audio.
- Integrated translation and server-side synthesis into the desktop phone-audience phrase worker. Caption delivery remains independent when speech synthesis fails.
- Updated the phone viewer to fetch and play newer WAV phrases, retain optional device voice fallback, and stop translated audio in No Translation mode.
- Added tests for locale matching, empty text rejection, WAV delivery, state JSON safety, and single-language audio blocking.
- Validation: Python compilation passed; `python -m pytest -q` passed 346 tests.
- Not validated here: physical Windows SAPI voice inventory, actual audio quality on a church PC, phone speaker playback, or real-network latency.

## Combined Phases 58–62 — Church Ministry Platform
- Audio phrase FIFO buffering, ordered retrieval, bounded capacity, and single-language clearing added.
- Public ministry portal routes and content store added; QR root now opens the portal home.
- Added health and queue metrics endpoints, allow-listed media serving, and public HTTPS URL validation.
- Added PySide6 controls for opening/editing the ministry profile and configuring the public URL.
- Added end-to-end HTTP tests for portal routes, profile, health, asset allow-list, audio ordering, overflow, and mode safety.

### Phase 64 identity setup
On first launch, complete the **Set up your church identity** wizard. Upload a PNG/JPG/WEBP church logo and enter the organisation's details. To edit later, open Phone Audience and select **SET UP / EDIT CHURCH IDENTITY**. The profile is stored locally in `%USERPROFILE%\\K2VORA\\ministry_portal\\portal.json`; the public QR opens the portal URL and reflects the saved identity. Configure a real HTTPS public host/tunnel separately for visitors outside the local network.

### Phase 65 multi-platform streaming

- Add one RTMP/RTMPS server URL plus stream key per line in Streaming & Recording.
- Use the live server URL/key provided by each platform; do not paste public profile URLs here.
- Run preflight, then start the K2VORA programme output. Each destination has its own encoder process and health status; local recording may run concurrently.
- Validate with private/unlisted test broadcasts before any public service. URL validation is not platform authorization. TikTok LIVE stream-key access is account/region dependent.
- Stream keys are not stored in saved broadcast profiles. Treat them as passwords.
