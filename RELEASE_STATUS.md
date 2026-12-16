# K2VORA Release Status — Phase 35

## Phase 35 — Phone Audience Language Selector (2026-12-15)
- Added a local-network phone viewer page and QR-code workflow.
- Each phone independently selects a target language; the desktop operator chooses automatic or manual spoken source language and enables target languages.
- Added per-phrase translation fan-out using installed offline Argos pairs or the configured online translation provider.
- Added optional compatible video embed and browser-device speech playback when a matching voice is installed.
- Added 6 phone-service HTTP/catalogue/validation tests. Full suite: 299 tests passed.
- Scope boundary: LAN-only, captions-first. Public internet relay, server-generated translated audio, and physical Windows/phone acceptance remain future work.

## Phase 34 — Multilingual Preaching Assistant (2026-12-15)
- Added conservative phrase-level language hints for English, Luganda, Kiswahili and Tajik.
- Added mixed-language phrase tracking and live Voice & Language Studio status.
- Ambiguous phrases remain undetermined; transcript text is never rewritten.
- Verification in build environment: 293 tests passed. Windows GUI and physical microphone acceptance remain pending on the target PC.

# K2VORA Studio — Updated Development Build Status

This archive contains an updated development build. It is **not yet certified for a critical live broadcast**.

## Changes in this revision

- Completed the Graphics Studio TAKE workflow: preview-only graphics no longer leak onto programme before an explicit TAKE action.
- Added an on-programme/off-air state indicator and a dedicated TAKE GRAPHIC OFF AIR control.
- Full-screen graphics now update on programme when the operator edits their text or composition while live; lower thirds update in place over the active camera/media background.
- Taking a camera after a full-screen graphic clears the full-screen graphic and restores live camera operation. The continuous ticker remains an independent programme overlay.

- Reorganised the actual PySide6 application into six top-level production workspaces: Live Production, Graphics Studio, Audio Console, Ministry Presentation, Media & Playout, and Streaming & Recording. The existing production pages and shared compositor/streaming services are retained and placed in the relevant workspace.
- Updated the workspace visual hierarchy and styling so the six production departments are directly accessible rather than nested inside four broad sections.
- Expanded the audio console's eight visible channel strips with individual gain faders, mute and solo controls. The strip controls apply to the running mixer; solo isolates the selected channel(s), and the master fader remains connected to the mixer.
- Bounded camera discovery to eight indices by default, validated that a discovered device can return a frame, and ensured each probe handle is released. The camera count remains hardware/driver dependent.
- Updated navigation shortcuts so Media, Streaming, Outputs, Speech, Bible, Service and Camera shortcuts open their new workspace locations.

## Automated checks performed for this archive

- Python compilation: passed.
- Automated unit/integration suite: 28 tests passed, including Bible import/search, template rendering, compositor behaviour, audio routing primitives, FFmpeg recording, media-audio injection and stream output-profile validation.
- ZIP integrity: checked when packaging this archive.

## Not verified

- The PySide6 GUI could not be launched in this build container: PySide6 is not installed and package installation was blocked by unavailable network access. The user's Windows environment already has PySide6 installed, but this archive still needs a GUI launch and interaction test on that machine.
- Camera/capture-card operation, multichannel audio devices, Windows audio drivers, projectors, RTMP credentials, internet upload, long-duration A/V synchronisation and full church-service rehearsal require the target hardware.
- The graphics studio currently provides template-driven composition, logo/photo placement, ticker/lower-third overlay, preview, PNG export and programme take. It is not yet a full arbitrary drag-and-drop layer editor or 3D virtual-production compositor.
- Bible editions are not bundled. Import only editions whose licence permits the intended use. NKJV and other copyrighted editions require appropriate permission/licensing.
- Offline Luganda speech recognition/translation accuracy needs model availability and native-speaker testing. Speech-to-text is not synthetic-voice detection.

Do not treat the application as broadcast-certified until the Windows hardware acceptance checklist and a full service rehearsal pass.

## FIX4 work completed in this revision

- Graphics Studio now supports reusable `.k2v` design-project save/open files. A project preserves the selected template, text fields, church/giving details, image paths, motion speed and speaker-photo placement.
- Speaker-photo placement is adjustable on the actual composition canvas using horizontal position, vertical position and width controls. The same composition renderer is used by the live preview, 1920×1080 PNG export and programme take, so the exported/live result follows the editor controls.
- Lower-third mode now takes the transparent lower-third overlay to programme rather than incorrectly replacing the camera picture with a full-screen graphic. Other graphic modes continue to take as full-screen compositions.
- Added consistent rendering of church and giving details to the main graphic preview/export path.

## FIX4 verification boundary

- Python compilation and the existing 23 automated tests pass, including FFmpeg recording and audio routing tests.
- The PySide6 GUI still has not been launched in this build environment; therefore interactive save/open dialogs, visual layout, and Windows hardware integration are not claimed as verified here.
- Full arbitrary multi-layer drag/drop editing is not included in this revision. This is a stronger template-based composition editor with saved editable projects and photo placement controls.

## Graphics-to-programme verification notes

- Added automated compositor tests for a transparent lower third over live camera video, removing the graphic to restore clean video, full-screen graphic take, and independent ticker compositing.
- The application now distinguishes graphics preview from graphics explicitly taken to programme. The GUI workflow is source-implemented but still needs a Windows PySide6 interaction test.


## FIX7 startup hotfix

- Hardened the template portrait placeholder renderer with clamped, ordered drawing bounds and radius limits so small gallery thumbnails cannot produce inverted Pillow rectangles.
- This specifically addresses the `ValueError: x1 must be greater than or equal to x0` startup crash reported from `templates.py`.
- Re-tested all built-in templates at 160×90, 300×169, 320×180, 640×360, 1280×720 and 1920×1080.


## Midweek service-test update
- Expanded explicit Bible-reference parsing to recognize common Luganda book names and Luganda reference words (for example, "Yokaana essuula 3 olunyiriri 16") after speech has been transcribed.
- Added `docs/MIDWEEK_SERVICE_TEST_GUIDE.md` with a practical service setup and safe fallback checklist.
- This does NOT add a Luganda speech-recognition acoustic model, automatic language identification, or quotation-only verse matching. A suitable language model must be supplied and tested separately.
- The current application remains a development/service-test build, not broadcast-certified.


## Bible operator workspace reorganization — 2026-12-13

- Rebuilt the actual Ministry Presentation > Bible page into a TajiCast-inspired operator surface rather than a generic stacked library form.
- Top operator row: live transcript, scripture preview and audience-output preview.
- Central reference controls: edition, book, chapter, verse, preview and take-to-output.
- Lower operator row: service queue, Bible search results and recent speech-detected references.
- Added compact Auto Detect, output target and Bible import controls; retained the licensed-text import/source management section in a collapsible panel.
- Live transcript mirrors the existing speech-recognition engine. Detected references populate recent detections and update the reference controls only when Auto Detect is enabled.
- Queue and Take actions use the existing Bible database and existing independent display routes; dual-language output retains independently configured editions. No Bible text is rewritten.

### Verification boundary for this revision
- Python compilation passed.
- 29 automated tests passed, including the existing FFmpeg recording and audio/media tests.
- PySide6 is not installed in this build environment, so the reworked desktop GUI could not be launched or visually/interaction-tested here. The new operator workspace requires a Windows GUI acceptance test before live service use.


## TajiCast-style operator sizing, settings and camera update — 2026-12-13

- Rebalanced the Bible operator panels as proportional splitters: live transcript, preview and live display across the top; queue, Bible search and recent detections below.
- Rebuilt the camera workspace with equal-width Preview and Programme monitors, matching 16:9 minimum view areas, and a 16-input multiview grid. Preview follows the selected camera; Programme changes only after TAKE.
- Expanded Windows camera discovery to 16 indices (driver/hardware dependent) and added requested capture resolution, frame-rate and mirror preferences. Requested camera format is applied on connection; actual negotiated format is reported where available.
- Added a top-bar Settings entry point and a settings navigator covering Appearance, Audio device inventory, Bible translations, Display Mode, Outputs, Cameras, Theme Designer, Library & Backup, Remote Control status, Keyboard Shortcuts, Help/About and System Diagnostics.
- Added Compact / Comfortable / Large interface density choices, persisted locally. Added a live lyrics Size slider (28–76 px), persisted locally and used by the lyrics programme renderer.
- Settings output profile applies to the existing FFmpeg profile where supported. The core compositor remains 1920×1080; selecting a capture source at 4K does not mean the complete programme path is 4K.
- Added camera-discovery regression tests proving the default scan checks 16 indices and releases all probe handles.

### Verification boundary
- Python compilation passed.
- 32 automated tests passed (29 existing tests plus 3 camera-discovery / programme-camera selection regression tests).
- PySide6 is unavailable in the build container, so desktop GUI startup, DPI scaling, actual camera negotiation, multiview performance, and camera-driver compatibility have not been physically verified.
- TajiCast's public guide was used as a workflow/layout reference. K2VORA does not copy proprietary source code or claim identical pixel dimensions; it uses the same kind of proportional operator layout and corresponding settings categories while retaining K2VORA's own engines and visual identity.

## Social sign-in and platform integration readiness — 2026-12-13

- Added a real Settings > Social accounts section separating K2VORA identity sign-in from external social-platform connections.
- Added a typed integration registry for Google sign-in, Facebook sign-in, YouTube Live, Facebook Live and TikTok. Every provider is explicitly marked **Not configured**; no fake connected status or nonfunctional Connect button is shown.
- Added developer-setup links and documented OAuth/backend security prerequisites.
- Existing manual RTMP streaming remains available and unchanged.
- Added three regression tests for provider registry coverage, not-configured status and TikTok capability boundaries. Total automated tests: 35 passed.

### Not yet implemented / required before real account connections
- Google/Facebook K2VORA sign-in, account identity service, OAuth callbacks and token exchange.
- YouTube channel authorization and liveBroadcast/liveStream API operations.
- Facebook Page authorization and Live publishing.
- TikTok authorization and Content Posting API operations; direct TikTok Live API availability is not assumed.
- Secure token storage, refresh/revocation and backend OAuth broker.
- Provider developer applications, credentials, consent-screen configuration, redirect URIs and app reviews are not included in the ZIP and must be supplied/configured by the owner.


## Social integration milestone — Google / YouTube OAuth foundation

- Implemented installed-desktop Google OAuth using a system browser, loopback-only callback, unpredictable state, PKCE S256 and authorization-code exchange.
- Added YouTube channel verification after consent and protected refresh-token storage through the OS credential vault (`keyring` optional dependency); there is no plaintext fallback.
- Added Settings controls to select a Desktop OAuth client JSON, connect Google/YouTube and remove the local saved token.
- Clearly separated YouTube authorization from K2VORA account sign-in; the latter still requires the central identity service.
- Remaining: Windows end-to-end OAuth acceptance, token refresh/API client, YouTube live broadcast operations, Facebook and TikTok integrations.

## Production reliability hardening — 2026-12-13

- Added validation for encoder frame rate (1–120 FPS) and common bitrate formats before FFmpeg starts.
- Hardened both programme-frame and file-source startup so that if a second encoder (for example, the local recording process) fails to launch, any already-started process is terminated and cleaned up.
- Consolidated encoder shutdown handling, including bounded terminate/wait and kill fallback.
- Added regression tests for invalid encoder settings and partial-startup cleanup.
- Verification: Python compilation passed; 43 automated tests passed.
- Still required: launch and interact with the PySide6 desktop app on Windows, and test actual cameras, audio devices, displays and RTMP destinations on the target hardware.

## 13 December 2026 — operator typography consistency

The UI now has a shared typography scale and normalizes legacy inline widget font sizes after the workspaces are built. Compact/Comfortable/Large appearance settings adjust control spacing without changing the text hierarchy. Three new tests cover the scale and normalization behavior. Compilation passed and the full suite reports 46 passing tests. Windows GUI rendering remains unverified because PySide6 is not installed in the build environment.

## Operator control-room completion pass — 2026-12-13

- Standardized panel headings to the shared 14 pt token and applied consistent splitter handle sizing across the workspace.
- Reworked camera multiview into a 4 × 4 input grid with stable physical camera-index placement and explicit no-signal states. Preview and Programme remain distinct; Preview follows the selected source and Programme changes only on TAKE.
- Corrected a camera-frame dashboard preview reference that could prevent the compositor from receiving frames after camera capture. The dashboard now uses an explicitly created QImage for the active programme source and the selected source for Preview.
- Corrected the top-level Settings shortcut so it opens the existing Settings page instead of evaluating a nonexistent workspace key.
- Reorganized Audio Console channel selection so the selected channel's pan, mute, programme and monitor controls are loaded and applied alongside the strip fader/mute/solo controls.
- Reorganized the output manager into Available Displays, Output Routing and Auxiliary Video sections.
- Reorganized livestream setup into Stream Destination, Encoder Profile and Local Recording sections, with a clear start/stop action row and standby status panel.
- Added five operator-layout regression tests covering the Settings route, camera multiview, camera-frame preview path, stream sections and output-manager sections.
- Verification: Python compilation passed; 51 automated tests passed.
- GUI launch and real camera/audio/display/RTMP acceptance remain outstanding because PySide6 and the target Windows hardware are not available in this build environment.


## Operator control-room continuation — 13 December 2026

### Implemented in this continuation
- Added Previous / Next workspace controls with an active workspace indicator and boundary-aware disabled states.
- Added consistent minimum panel widths and splitter stretch behavior to the Bible operator and Graphics Studio.
- Reduced the template-gallery footprint so the graphics canvas retains more room on laptop displays.
- Wrapped Settings sections in resizable scroll areas.
- Added explicit Offline Vosk and Online OpenAI transcription provider selection.
- Added microphone input selection and refresh.
- Added five-second online microphone segmentation with background transcription, error reporting, and a stop path.
- Added API-key storage through the OS credential vault (`keyring`) and support for `K2VORA_OPENAI_API_KEY`; the API key is not written to QSettings or the K2VORA database.
- Added explicit provider/model/dependency/credential status reporting.
- Added short rolling transcript context for Bible-reference detection across online audio segment boundaries.
- Updated online transcription to the current `gpt-transcribe` model and added Bible-book vocabulary hints.
- Added regression tests for online request formatting/errors, required reference examples, navigation controls and settings scrolling.

### Automated verification
- `python -m compileall -q k2vora tests`: passed.
- `python -m unittest discover -s tests -v`: 58 tests passed, 0 failed.

### Not verified / remaining engineering work
- PySide6, sounddevice and Vosk are not installed in this build environment. The desktop UI, actual microphone capture, audio devices and Windows layout/DPI have not been launched or physically tested here.
- The online API request path is unit-tested with mocked HTTP responses. No real API key or provider request was used; account access, billing, internet performance and live transcription quality remain unverified.
- Online microphone transcription is five-second file-transcription segments, not a persistent low-latency Realtime session.
- Luganda speech recognition accuracy has not been validated; only the existing parser aliases are present.
- The existing Graphics Studio remains primarily template/composition based. Full arbitrary multi-layer editing, drag/drop object positioning and a complete shape/layer design system are not yet implemented.
- Physical camera/capture-card, projector, multiview, audio mixer, streaming and recording acceptance tests remain required on the target Windows laptop.
- Social-media accounts were not connected or tested. Existing integrations remain untouched.


## Multilingual foundation update — 13 December 2026

69 automated tests pass. English/Luganda/Kiswahili core navigation, Bible edition language labels, multi-language online speech hints, detected-language display, and manual online text translation were added. Real provider, microphone, Luganda accuracy and Windows GUI tests remain outstanding. See `docs/MULTILINGUAL_UPDATE_2026-12-13.md`.

## 13 December 2026 — separate Bible reference detection

- Expanded the reference parser for numeric references, common English spoken numbers, ordinal Bible-book names and selected Luganda/Kiswahili aliases.
- Added a distinct detection list and a selected-reference detail panel that compares verse text across all imported Bible editions.
- Manual transcript detection now adds all unique matches; live speech detections update the same panel.
- AUTO DETECT updates the operator reference and preview but does not automatically take scripture to the audience output.
- Verification for this revision: 78 automated tests passed and all 32 Python files compile. PySide6 is not installed in this build environment, so the GUI has not been launched here.


## 13 December 2026 — sermon intelligence and online/offline speech continuity

- Added segment-level automatic fallback from failed online transcription to the selected installed Vosk model.
- Added Voice & Language Studio sermon analysis: online AI classification and structured notes, with a clearly labelled offline keyword-based fallback.
- Added mocked tests for fallback behavior and sermon analysis.
- `python -m compileall -q k2vora tests`: passed.
- `python -m unittest discover -s tests -v`: **92 passed, 0 failed**.
- Release ZIP integrity check: passed.
- Not verified: live API requests, installed Vosk model inference, physical microphone, PySide6 desktop GUI, Windows hardware, projector routing, OBS/vMix interoperability, live streaming and Luganda/Kiswahili ASR accuracy.

## Phase 3 — grounded multilingual semantic Bible study — 13 December 2026

- Added a dedicated Semantic Bible AI Study action in AI Voice.
- Online workflow performs multilingual sermon-concept extraction, searches the locally imported Bible corpus, and asks the AI to explain candidate connections.
- Language priority is English, then Kiswahili, Luganda, then other languages.
- Added local-corpus grounding: the AI can recommend only passage references present in the candidate set retrieved from the user's imported Bible editions; unsupported/invented references are filtered out.
- Added an offline retrieval fallback with explicit limitations and operator review warnings.
- Preserved existing Bible import support for CSV, JSON, USFM/SFM and ZIP archives of USFM/SFM.
- Added tests for language priority, offline fallback labelling, response parsing, candidate-reference grounding and the two-step online semantic workflow.
- Verification: Python compilation passed; 104 automated tests passed, 0 failed.
- Not yet verified: live API credentials/requests, actual English/Kiswahili/Luganda sermon quality, Luganda ASR accuracy, Windows GUI launch, and church-service acceptance.
- This is a grounded semantic-assistant foundation, not yet an exhaustive vector-indexed Bible research system. Offline mode remains retrieval assistance rather than full AI interpretation.

See `docs/SEMANTIC_BIBLE_AI_PHASE3_2026-12-13.md` for details and Bible import guidance.


## Phase 4 — low-latency realtime speech update

- Added a persistent OpenAI Realtime transcription WebSocket using `gpt-live-transcribe` as the default online model.
- Replaced five-second WAV uploads in the new realtime mode with 24 kHz PCM audio frames sent continuously over one connection.
- Added minimal-delay transcription settings, sermon/Bible vocabulary hints, client-side silence commits and a 2.5-second maximum utterance duration.
- Added a dedicated live-caption panel for transcript deltas; finalized text continues into the transcript and existing Bible-reference detector.
- Retained the previous segmented `gpt-transcribe` path as a selectable legacy option and retained Vosk fallback when configured.
- Default realtime language hints are English and Kiswahili. Luganda ASR support remains unverified; unsupported provider language hints must not be assumed.

### Phase 4 verification boundary

- Python compilation passed.
- Automated suite: 108 tests passed, 0 failed.
- New tests cover Realtime session configuration, incremental transcript delta accumulation, final transcript events, language metadata and provider error events.
- Tests use mocked API/provider behaviour. No live API key, network session, physical microphone, sound-desk feed or TajiCast side-by-side test was available. Therefore this release does **not** claim measured speed superiority over TajiCast.
- PySide6 GUI and Windows microphone/driver operation remain to be tested on the church computer.
- See `docs/REALTIME_SPEECH_PHASE4_2026-12-13.md` for setup and benchmarking instructions.

## Phase 5 — realtime caption responsiveness and reliability — 13 December 2026

- Corrected the Realtime transcription delay setting to the documented `low` value.
- Added a session-configuration acknowledgement gate before microphone audio is sent.
- Reduced capture blocks to 50 ms, added 200 ms pre-roll, lowered the voice gate threshold, and tightened client-side commit windows (350 ms silence / 1.5 s maximum speech window).
- Added a measured first-partial latency indicator from first detected speech to first provider transcript delta.
- Verification: Python compilation passed; 108 automated tests passed, 0 failed. Tests mock provider and microphone behaviour.
- Not verified: live API request, physical mic/sound desk, Windows GUI/driver behaviour, Luganda ASR quality, or side-by-side TajiCast speed. No speed-superiority claim is made.
- See `docs/REALTIME_SPEECH_PHASE5_2026-12-13.md`.

## Batch 2 — intelligence and broadcasting — 14 December 2026

- Retained the existing realtime multilingual speech pipeline, Vosk option/fallback, Bible-reference detection, sermon analysis, camera switching/multiview, audio mixing, and FFmpeg stream/recording workflows.
- Fixed offline sermon-note whitespace, sentence splitting, and line-break formatting.
- Added per-output stream/recording health reporting. A failed stream is now shown as `DEGRADED` if local recording continues, rather than being hidden by the surviving process.
- Updated the livestream panel to show stream and recording status separately.
- Verification: Python compilation passed; 124 automated tests passed, 0 failed.
- Not verified on physical equipment: PySide6 Windows GUI, microphones/sound desk, cameras/capture cards, projector routing, live API/provider transcription, RTMP connection, and actual recording quality. Automatic RTMP reconnection is not claimed by this batch.
- See `docs/BATCH_2_INTELLIGENCE_BROADCASTING_2026-12-14.md` for the exact scope and acceptance limits.

## TajiCast-style operator workflow — 14 December 2026

- Added a three-panel Lyrics / Set List workspace with searchable library, persistent ordered set list, song management, lyric-slide preview/navigation, separate Program Preview and Live Display, explicit TAKE and CLEAR LIVE controls, themes, backgrounds and font sizing.
- Corrected the live-preview boundary: changes made while preparing the next slide do not replace the slide already taken live. Only a new TAKE updates the LYRICS output route.
- Preserved the later camera/media split-screen source tree and the existing Bible, voice, graphics, audio and streaming/recording modules.
- Added regression tests for set-list controls and preview/live isolation.
- Verification: Python compilation passed; 130 automated tests passed; release ZIP integrity checked.
- Not verified: PySide6 GUI launch/interaction, Windows devices, physical display routing, camera/audio hardware, RTMP, and full-service rehearsal. PySide6 is not installed in this build container.

## Phase 3 multilingual semantic retrieval — 14 December 2026

- Expanded cross-language sermon concept matching across English, Kiswahili and Luganda, including common ministry vocabulary and cautious Kiswahili verb-prefix normalization.
- Offline semantic study now reports vocabulary-based Kiswahili/Luganda signals, clearly labelled as hints rather than definitive language detection.
- Retrieval remains grounded only in the installed local Bible corpus; suggestions and scores are not doctrinal certainty.
- This package includes five licensed/public-domain Bible archives in `assets/bibles`: KJV, WEB, WEB Updated, WEB British and Biblica Open Luganda Contemporary Bible 2014. The Luganda edition is CC BY-SA and attribution/licence notices are retained. BSB is not included in this archive.
- All five archives passed ZIP integrity checks and were imported into a temporary test database: 162,431 verse rows across five editions.
- Full automated suite: 142 tests passed. Python compilation passed.
- PySide6 GUI, physical microphone recognition quality, live API calls and Windows hardware/service acceptance were not tested in this build environment.

## Phase 4 — Sermon Intelligence

Offline sermon analysis now creates a structured transcript-grounded brief with theme classification, transcript point excerpts, repeated-word counts, cautious Kiswahili/Luganda vocabulary hints, and operator review questions. It does not invent scripture references. Automated suite: 144 tests passed. Windows GUI and live hardware still require user-side acceptance testing.

## Phase 5 — Live Preacher Assistant

- Added a debounced live passage-suggestion panel to AI Voice. Completed speech phrases trigger background retrieval from the locally installed Bible library.
- Suggestions show reference, edition, match score, verse text and matched words; operators can pause/resume or refresh suggestions.
- A selected passage can be added to the Director cue queue for preview. Nothing is auto-projected or taken live.
- Live suggestion retrieval is local-only and does not send sermon transcript text to an AI service.
- Added regression coverage for the UI workflow and local-only retrieval contract. Full automated suite: 148 tests passed. Windows GUI, microphone and projection hardware still require a real-device rehearsal.

## Phase 6 — Projector Caption Studio refinement

- Added operator-selectable live caption placement: lower third, upper area or centre.
- Added adjustable translucent backing opacity (50–95%) alongside existing font size and completed-phrase hold controls.
- Caption placement and opacity are saved in QSettings and affect only the LIVE CAPTIONS route; the ordinary PROGRAMME route is unchanged.
- Added rendering regression tests for placement, opacity and backward-compatible defaults.

## Phase 7 — Live Translation Captions

- Added opt-in live translation for completed speech-recognition segments using installed Argos Translate language pairs.
- Translation runs on a background worker; microphone capture and the Qt interface remain responsive.
- Added a translation review preview, status messages, and clear-preview control.
- Added explicit operator approval to place a translated phrase into the live caption overlay. Translation is never auto-projected.
- Original recognized speech remains in the retained transcript; live translation is offline/local and does not send sermon audio or text to an online service.
- Added contract tests for opt-in behavior, background processing, sequence handling, and operator approval.
- Online full-transcript translation remains available as a separate manual action; automatic online translation is not enabled.

## Phase 8 — Dual-language projector captions

- Added a dedicated DUAL LANGUAGE CAPTIONS output route with original recognized speech in the upper band and operator-approved translation in the lower band.
- Split source and translation overlay state so approving a translation no longer destroys the original phrase needed by dual-language display.
- Existing single LIVE CAPTIONS mode prefers an approved translation when available, otherwise showing original speech.
- Translation remains opt-in, local/offline and operator-approved; nothing is automatically approved or taken live.
- Automated suite: 161 tests passed. Python compilation passed. Windows GUI, physical projector readability and microphone/hardware behavior still require a real-device rehearsal.

## Phase 9 — Automatic Bible reference and passage projection

- Added start/end verse controls and propagated spoken verse ranges through detected-reference review and Director Bible cues.
- Bible operator preview and Scripture A/B/Dual Scripture output now render all selected verses in the passage range instead of silently showing only the first verse.
- Director preview and TAKE LIVE preserve the full passage range. Live projection still requires an explicit operator preview and confirmation; speech detection never auto-projects.
- Python compilation passed; full automated suite: 166 tests passed. Windows GUI, microphone and physical projector routing still require real-device acceptance testing.

## Phase 10 — Smart Sermon-to-Slides — 2026-12-15

- Added a local transcript-grounded slide builder that creates a title slide and verbatim sermon-point slides from complete sentences in the recognized transcript.
- Added Graphics Studio controls to generate a deck and navigate a dedicated preview without touching the live programme.
- Generated slides are loaded into the existing slideshow controller in a stopped state; the operator must explicitly start playback to put them on programme.
- No Bible references, quotations, or theological claims are fabricated by the slide builder.
- Verification: Python compilation passed; 5 focused tests passed; full suite passed (171 tests); archive integrity checked.
- Windows PySide6 interaction, actual projector output, and hardware/live-service testing remain outstanding.

## Phase 11 — Live Worship Song Detection — 2026-12-15

- Added debounced transcript-to-lyrics matching in the Lyrics / Set List workspace. It searches only the operator's locally imported song library.
- Suggestions show a match score and supporting heard words; the operator can review the candidate in preview and explicitly SEND TO LIVE using the existing workflow.
- Added an enable/disable preference and clear action. Detection never replaces the current live lyric output.
- This is speech-transcript matching, not melody/audio fingerprint recognition, and it cannot identify songs absent from the local library. No external lyric catalogue is queried.
- Verification: Python compilation passed; full automated suite: 175 tests passed. Windows GUI, microphone recognition quality and physical projector output still require real-device testing.

## Phase 12 — Smart Church Service Manager — 2026-12-15

- Upgraded the existing Service Planner with an operator-controlled running-order checklist and progress bar.
- Agenda items support optional estimated durations using `[minutes]` syntax. Completed items are stored locally per saved service and restored when the run sheet is loaded again.
- Added NEXT PENDING plus quick navigation to Bible and Lyrics workspaces. Checklist actions never change the audience output or automatically trigger a live cue.
- Added isolated service-flow parsing and state tests. Python compilation passed; full automated suite: 180 tests passed. Windows GUI and real projector/service rehearsal remain outstanding.

## Phase 13 — Smart Church Media Library — 2026-12-15

- Expanded Media Play-out into a searchable local asset catalogue for images, videos and audio, with recursive folder import.
- Added editable display titles, categories, tags, operator notes and favourites, plus search and category/favourite filters.
- Kept media file paths as the playback identity and preserved the existing operator-controlled SEND TO PROGRAM workflow and Director cue integration.
- Added a separate `media_catalog` table without moving or rewriting existing media files or existing media rows. No cloud upload or automatic playout is performed.
- Added media catalogue tests. Python compilation passed; full automated suite: 184 tests passed. Windows GUI, codecs, audio routing and projector output still require real-device acceptance testing.

## Phase 14 — Smart Church Announcements Studio — 2026-12-15

- Added a local announcement planner for church notices, events, services, youth, children, giving and outreach announcements.
- Added editable headline/body/category, local scheduled date and time, venue, contact details, optional background image, and Draft/Scheduled/Presented states. Records are stored in a dedicated SQLite table.
- Added searchable announcement list, reminder status (upcoming, due within one hour, past scheduled time), poster preview and 1920×1080 PNG export.
- Added an explicit TAKE TO PROGRAMME action. Scheduled times are reminders only: there is no automatic playout, and deleting an announcement never deletes its referenced background image.
- Added isolated persistence, validation, reminder-state and poster-rendering tests. Windows GUI and physical projector acceptance testing remain required.

## Phase 15 — Broadcast Preflight & Stream Profiles — 2026-12-15

- Added a local broadcast profile manager with Church HD, Low bandwidth, and Mobile backup presets; custom profiles can be saved and deleted.
- Profiles persist resolution, bitrate, and FPS only. RTMP/RTMPS URLs and stream keys are not copied into profile storage.
- Added a read-only preflight checklist for FFmpeg availability, encoder settings, RTMP/RTMPS destination format, optional media-source existence, and recording-folder/free-space checks.
- Added FPS selection to both file-source and live-programme encoding paths. Preflight never starts an encoder or publishes; operator must still press START STREAM / RECORD.
- Added focused persistence, validation, and preflight tests. Python compilation passed; full suite: 199 tests passed. Windows UI, FFmpeg runtime, provider ingest, network stability, audio sync, and physical output still require real-device testing.

## Phase 16 — Smart Church Broadcast Dashboard — 2026-12-15

- Added a consolidated operator status panel to the Live Production control room, retaining the existing Preview and Programme monitors.
- Separately reports stream and recording status, including degraded multi-target output and recording-only operation; displays master audio peak/mix state.
- Displays active service run-sheet progress and recent local recording count/latest filename.
- Refreshes from the existing one-second stream health timer and is monitoring-only: no automatic start, stop, publish, or programme cue actions.
- Added isolated status aggregation tests. Windows GUI and real hardware/FFmpeg/network acceptance testing remain outstanding.

## Phase 17 — Broadcast Session Logbook — 2026-12-15

- Added a local append-only broadcast event history in the existing SQLite database.
- Automatically logs operator broadcast start/stop actions and preflight outcomes; includes operator-authored notes and recent event review in the Live Production Control Room.
- Added CSV export of the latest 1,000 events. Stream destinations and stream keys are deliberately excluded from the log.
- The log is informational only and never controls live outputs.
- Added persistence, input validation and export tests. Windows GUI and real hardware/FFmpeg/network acceptance testing remain outstanding.

## Phase 18 — Smart Church Service Report — 2026-12-15

- Added local HTML service reports combining saved service metadata and agenda, operator run-sheet checks, date-matched broadcast log events, local recording inventory, and operator-entered Bible passages and notes.
- Added report history persistence and Archive controls to generate, review, and reopen reports.
- Clearly labels run-sheet checks as operator-marked, passages as operator-entered, and recordings as an inventory snapshot rather than attributing them to a service without evidence.
- Reports remain local under `~/K2VORA/reports`; no automatic sharing or upload.
- Added tests for metadata parsing, date-scoped event aggregation, saved progress, report persistence, and missing services. Windows GUI and real hardware/FFmpeg/network acceptance testing remain outstanding.

## Phase 19 — Smart Church Attendance & Participation Manager — 2026-12-15

- Added a local attendance register for each saved service plan.
- Operators can record members, visitors and guest ministers with optional group/ministry and note fields.
- Attendance states: Present, Apology and Absent; status changes and record removal are operator-controlled.
- Dashboard totals show registered attendees, each status, members, visitors and guest ministers.
- Added UTF-8 CSV export for a selected service.
- Attendance data remains in the local SQLite database; no biometric recognition, automatic check-in, upload or messaging is performed.
- Added three unit tests for validation, summaries/status updates/removal and CSV export.
- Verification: Python compilation passed; full automated suite: 213 tests passed.
- PySide6 is not installed in the build environment; Windows GUI and physical-device acceptance testing remain outstanding.

## Phase 20 — Smart Church Membership & Pastoral Follow-up — 2026-12-15

- Added a local directory for members, new visitors, returning visitors and guest ministers, with search and CSV export.
- Added explicit contact-permission handling: phone and email are not stored without permission, and withdrawing permission clears those fields.
- Added dated follow-up tasks with Open/Completed/Cancelled states and a dated interaction history for operator-entered pastoral contact records.
- Added Archive controls for contact creation/removal, follow-up scheduling, interaction logging, task completion and directory export.
- No messages are sent, and no automated outreach, cloud sync or contact discovery is performed.
- Added five focused tests for consent, validation, task lifecycle, interaction history, removal and export.
- Windows GUI and physical-device acceptance testing remain outstanding in environments without PySide6.

## Phase 21 — Smart Church Giving & Donations Manager (2026-12-15)

Added a local giving register for tithes, offerings, missions, building fund, welfare and other donations. Operators can record anonymous or named giving, amount/currency, payment method, reference and notes; search and filter records; edit/delete records; and export CSV. Summary totals are separated by currency to prevent invalid cross-currency aggregation. Validation covers dates, positive amounts, currency codes, categories, methods and field lengths. This is a local bookkeeping tool only: it does not process or verify payments or issue proof-of-payment/tax receipts. Automated tests cover persistence, anonymity, validation, currency-safe totals, filtering, editing/deletion and CSV export.

## Phase 22 — Smart Church Finance & Expense Management (2026-12-15)

- Added local expense tracking with date, description, payee, amount/currency, category, payment method, reference and notes.
- Added expense search/filter, edit/delete and UTF-8 CSV export.
- Added monthly budgets by category and currency, with actual spending, remaining balance, utilization percentage and over-budget indication.
- Budget records are updated by month/category/currency; totals and budgets are kept separate by currency, with no implicit exchange conversion.
- No bank integration, payment processing, reconciliation or tax/accounting certification is provided.
- Added automated tests for validation, persistence, currency separation, budget calculations/upsert, editing/deletion and CSV export.

## Phase 23 — Smart Church Financial Reports (2026-12-15)

- Added a consolidated date-range report combining local giving and expense entries.
- Shows giving, expenses and net recorded movement separately for every currency; no cross-currency addition or implicit conversion.
- Includes giving and expense category totals, monthly rollups and detailed registers, with a locally generated HTML report.
- Added Archive controls to preview totals and generate/open the report for a selected period.
- Report clearly states that it is not an audited financial statement, bank reconciliation, proof of payment or tax receipt.
- Added five tests for date filtering, currency-safe net calculations, category totals, monthly rollups, HTML escaping and export.

## Phase 24 — Smart Church Dashboard (2026-12-15)

- Added a read-only dashboard in Archive that consolidates saved service plans, attendance, membership follow-ups, giving, expenses and latest broadcast-log activity.
- Added a selectable date range for giving and expense totals; attendance and membership are explicitly presented as all-time/current-directory figures because those records are not consistently date-scoped.
- Calculates net recorded movement across the union of currencies found in giving and expenses, preserving currency separation and correctly showing expense-only currencies as negative movement.
- Added a shortcut to inspect the latest saved service plan. Dashboard actions do not start/stop broadcasts or mutate source records.
- Added tests for cross-module aggregation, overdue follow-ups, currency isolation, expense-only currencies, date validation and empty states.
- Verification: Python compilation passed; full automated suite: 238 tests passed. PySide6 is not installed in the build environment; Windows GUI and physical-device acceptance testing remain outstanding.

## PySide6 graphics and desktop runtime completion — 2026-12-15

- Added a unified Qt 6 visual stylesheet for the full K2VORA interface, including controls, navigation, tables, lists, dialogs, scrollbars, sliders, progress bars, tooltips and splitters.
- Added a K2VORA SVG application icon, consistent Segoe UI font, application metadata and fractional Windows display-scale handling.
- Constrained the dependency to PySide6 6.x and added a real Qt widget startup smoke test to the Windows launcher. The launcher logs the installed PySide6/Qt versions and displays diagnostics if Qt cannot initialize.
- Existing six production workspaces and all ministry/management features are retained.
- Python compilation and automated tests are verified in this build environment. The container lacks PySide6 and cannot install packages from the network, so the desktop GUI still requires a Windows launch and visual acceptance test.

## Phase 26 — Smart Church Events & Calendar (2026-12-15)

- Added a local church events calendar covering services, prayer meetings, Bible studies, conferences, outreach, youth, children, worship, fundraising and custom events.
- Added date/time, venue, contact and preparation notes; event search, status filters, upcoming schedule, editing, deletion and CSV export.
- Added Scheduled, Completed and Cancelled event statuses, with date/time validation and chronological ordering.
- Integrated the event calendar into the Archive workspace and added a next-upcoming-event summary.
- Calendar data is local. In-app upcoming visibility is provided; SMS/email/push alerts, background reminders while closed and external calendar sync are not included.

## Phase 27 — Smart Church Notifications & Reminder Centre (2026-12-15)

- Added a local in-app reminder centre for scheduled events and open pastoral follow-ups due within the next seven days, including overdue and due-today alerts.
- Added urgent/normal severity, chronological sorting, one-day snooze and 30-day dismissal; reminder state is persisted locally.
- Event edits produce a new reminder identity so changed source records can surface again.
- Archive reminder list refreshes on load and periodically while the desktop application is running.
- No SMS, email, push notifications, external calendar sync or reminders while the application is closed.
- Added tests for alert windows, overdue follow-ups, dismissal, source updates and snooze behavior.
- Verification: Python compilation passed; full automated suite: 251 tests passed. Windows GUI acceptance testing remains outstanding because PySide6 is unavailable in the build environment.

## Phase 28 — Smart Church Staff & Ministry Teams Manager (2026-12-15)

- Added a local directory for church staff and volunteers across pastoral, worship, media/broadcast, ushering, prayer, children, youth, outreach, administration, finance and technical ministries.
- Added role, ministry, status, search/filter, edit/remove and optional notes. Phone/email are retained only with explicit permission; withdrawing permission clears contact fields.
- Added dated duty assignments linked to staff, with optional time, service/event, notes and Scheduled/Completed/Cancelled status.
- Added active ministry headcounts, today's/overdue duty counts, and combined staff/duty CSV export.
- Integrated the manager into Archive & backup. Records remain local; no SMS/email messaging, payroll or external sync.
- Added six automated tests covering validation, consent, persistence, search/filter, duty scheduling/status, summaries, deletion and export.

## Phase 29 — Smart Church Volunteer & Team Coordination (2026-12-15)

- Added named ministry teams with department, description and roster membership, reusing the Phase 28 staff directory rather than creating duplicate people records.
- Added volunteer unavailability date ranges, a team-level availability list with clear action, and round-robin rotating duty generation. Rotations skip unavailable volunteers, avoid already scheduled duties on the same date and prevent duplicate assignment/date generation when rerun.
- Generated assignments use the existing ministry duty register so operators can review, complete, cancel or delete them through the existing controls.
- Added roster/unavailability CSV export and Archive UI controls for team creation, adding/removing members, recording unavailability and generating rotations.
- Staff removal also cleans Phase 29 roster and availability records.
- Corrected an inherited Phase 28 source-layout defect: staff callback methods had been indented beneath module-level `main()` after `sys.exit()`. They are now actual `Studio` methods, with a static regression test guarding this.
- Verification: Python compilation and full automated suite run for Phase 29. PySide6 is not installed in the build environment; Windows GUI acceptance testing remains required.

## Phase 30 — Integration & Stability Centre (2026-12-15)

- Expanded Settings → System diagnostics into an installation and data-health report covering Python, required/optional packages, FFmpeg, core project files, user-data write access, free disk space, SQLite integrity/schema and local Bible-library size.
- Retained read-only camera/display/audio inventory and added copy-to-clipboard plus JSON report export.
- Database health checks use SQLite read-only mode. The only diagnostic write is a temporary file to verify user-data-folder write access.
- Reports explicitly exclude credentials, stream keys/URLs, OAuth tokens, contact details and database contents.
- Added six tests for database integrity/read-only behavior, missing database handling, report export, privacy and UI integration.
- Verification: Python compilation passed; full automated suite: **273 tests passed**.
- Windows PySide6 GUI acceptance and physical hardware/service rehearsal remain outstanding; this phase does not certify broadcast readiness.

## Phase 31 — Windows GUI Integration & Acceptance Testing (2026-12-15)

- Added a real PySide6 desktop acceptance runner that constructs the `Studio` window and checks all six primary workspaces, department navigation, Bible/lyrics, graphics, audio/voice, media/announcements, streaming/outputs, diagnostics actions, director preview/TAKE handlers and Qt event processing.
- Added `run_phase31_acceptance.bat`; Windows operators can double-click it and retain the full report at `logs/phase31_acceptance.log`.
- Added platform-independent regression contracts for the acceptance runner and the explicit operator confirmation required by director TAKE.
- Verification in this build environment: **278 automated tests passed**; Python compilation passed. The acceptance runner correctly reports BLOCKED because PySide6 is not installed in this container. This is not represented as a successful GUI test.
- Windows desktop launch and the physical hardware/service rehearsal remain required. See `docs/WINDOWS_GUI_ACCEPTANCE_PHASE31_2026-12-15.md` and `docs/HARDWARE_ACCEPTANCE_CHECKLIST.md`.

## Phase 32 — Live Speech Session Safety & Reset (2026-12-15)
- Added a bounded rolling transcript buffer for live explicit-reference detection.
- Added a CLEAR SESSION action to reset the live transcript, detection context, recent detection list, and caption preview state without deleting saved records or changing audience output.
- Preserved operator confirmation: detected references are suggestions; explicit TAKE TO OUTPUT remains the publishing action.
- Added focused automated tests in `tests/test_speech_session_buffer.py`.
- Windows microphone/display rehearsal remains required; see `docs/SPEECH_SESSION_SAFETY_PHASE32_2026-12-15.md`.


## Phase 33 — Live Preaching Intelligence (2026-12-15)
- Added bounded, local-corpus sermon topic signals and operator-reviewed scripture suggestions.
- No automatic scripture projection; Windows microphone/GUI integration still requires on-device acceptance testing.

## Phase 50 status

Implemented microphone health monitoring and operator-controlled recovery. Finalized transcript phrases are preserved when retrying the recognizer. Automated unit/integration tests pass in the build environment; real Windows audio-device recovery remains a required acceptance test.


## Phase 51

Implemented a local crash-safe journal for finalized live microphone phrases, recovery controls in the AI Voice workspace, language/engine/session metadata preservation, and explicit discard. Recovery is review-only and does not publish to audience output. Automated suite: 320 passed. PySide6 desktop launch and physical microphone crash/recovery testing remain required on Windows.

## Phase 52 — Transcript history and export

Phase 52 adds a local archive for completed microphone transcripts, automatic archival on a non-empty stopped live session, an AI Voice history list, transcript reopen, and TXT/JSON export. Automated tests: 325 passed. The Windows GUI and physical microphone workflow still require target-device acceptance testing.

## Phase 53 — Live explicit scripture detection

**Source implementation:** integrated into the live preacher suggestion worker and Director preview-cue workflow. Directly spoken Bible references are resolved against the locally imported editions and clearly distinguished from thematic passage suggestions. Complete verse ranges are retained. Missing imported text is never invented; the operator must review and add a cue manually.

**Automated verification:** 330 tests passed; app and resolver Python compilation passed.

**Not verified:** PySide6 desktop launch, Windows microphone recognition accuracy, and real-service operation. This phase does not claim automatic Bible quotation recognition from raw audio; it works on text returned by the configured speech recognizer.

## Phase 54 — Multilingual Bible reference recognition

Phase 54 expands transcript-side scripture reference parsing with additional Kiswahili and selected Luganda Bible-book names and ordinal epistle forms. Results normalize to canonical Bible book names for local edition lookup. Ambiguous unnumbered book names are intentionally not assigned to a numbered book. Six focused tests added; full automated suite: **336 passed**. Python compilation passed. This is parser support, not a claim of universal speech-engine coverage; live recognition accuracy and the PySide6 GUI still need testing on the target Windows machine.

## Phase 55 — Bible Translation and Language Matching Centre
Status: implemented and automated-test verified.
- Added operator-controlled Multilingual Translation and No Translation / Single Language modes for the phone audience.
- Single-language mode serves only original recognized text to every viewer, clears translated caches, invalidates pending translation work, and disables phone-side speech synthesis of translated captions.
- Multilingual mode continues to serve independently selected target-language text when a translation pair is available.
- Automated validation: 339 tests passed; Python compilation passed.
- Not yet validated: Windows GUI interaction, physical phone/LAN test, real-time service latency, and global internet access.

## Phase 56 — Phone Audience Voice Availability & Read-Aloud Controls
Status: Implemented; automated tests passed. Phone viewers can inspect installed browser voices, choose an installed voice, and receive clear fallback messages. This remains device-local speech synthesis, not a server-generated multilingual audio broadcast. No Translation mode continues to suppress translated read-aloud.

## Phase 57 — Phone Audience Server-Side Translated Audio

Status: implemented and automated tests passed (346). Per-language translated WAV phrases can be synthesized on the host computer when a matching local `pyttsx3` voice is installed and delivered through the LAN phone viewer. Caption delivery remains available when synthesis is unavailable. Single-language / No Translation mode clears translated audio and blocks the audio endpoint. Windows voice inventory and real-device playback still require acceptance testing. See `docs/PHONE_AUDIENCE_SERVER_AUDIO_PHASE57.md`.

## Combined Phases 58–62 — Church Ministry Platform (2026-12-15)
- Added bounded ordered per-language audio queues and queue telemetry for phone translated audio.
- QR home route now opens a multi-page church ministry portal with live service, language join, sermon library, media/posters and about pages.
- Added a local editable portal profile and allow-listed media/sermon asset delivery.
- Added HTTPS public URL configuration for a separately configured reverse proxy/tunnel. No cloud hosting, domain, certificate or tunnel is provisioned by this desktop package.
- Added health/metrics endpoints and combined integration tests.
- Windows desktop, physical phones, live stream providers and remote HTTPS hosting still require deployment acceptance testing.

## Phase 64 — Generic Church Identity & Onboarding
- Removed the hard-coded Resurrection Center Church sample identity from new portal profiles and clears the former sample identity on upgrade.
- Added first-run church identity setup and a reusable edit screen with church name, logo, leader, denomination, location, contacts, service times, website and social channels.
- Added validated logo storage and a dedicated public logo endpoint; the portal header displays the selected logo and church name.
- QR remains bound to the portal address and automatically shows the currently saved church identity.
- Validation: 361 automated tests passed; Python compilation and both embedded portal JavaScript syntax checks passed. PySide6 desktop GUI runtime remains untested in this environment.

## Phase 65 — K2VORA brand + multi-destination RTMP output

- K2VORA remains the software/platform brand. The church portal identity remains customer-configurable and blank by default; no church is selected as the product identity.
- Streaming & Recording now accepts multiple RTMP/RTMPS destination URLs (one per line) and fans the same live programme frames/audio out to independent FFmpeg output processes, with a separate local recording output when requested.
- File-source streaming can also target multiple RTMP/RTMPS destinations. Output health is tracked independently per destination, so a partial failure is reported as degraded rather than hidden by another working destination.
- Stream keys are session-only in this UI and are not saved into broadcast profiles. Operators obtain each platform's current server URL and key directly from its Live Producer / Live Studio.
- Platform limitations are explicit: YouTube and Facebook require their own live setup and account permissions; TikTok LIVE / stream-key access depends on account eligibility, region and platform availability. K2VORA does not claim social-account OAuth connection or guaranteed platform acceptance from URL-format validation alone.
- Validation: Python compilation and automated tests; live provider credentials, a real public broadcast, Windows GUI/PySide6 runtime, and actual phone playback still require field acceptance testing.
- Phase 65 verification result: 363 automated tests passed and Python compilation passed. Embedded portal JavaScript syntax checks passed. PySide6 is not installed in the build environment, so the desktop GUI was not launched here; Windows hardware and authenticated platform broadcast acceptance remain outstanding.

## Phase 69 — Navigation Clarity & Expanded Theme Controls (2026-12-15)
- Fixed clipped Previous / Next department navigation sizing.
- Improved primary navigation viewport and nested tab navigation behaviour.
- Expanded saved appearance palette from four to nine customisable interface colour roles.
- Automated verification: 375 tests passed; Windows visual acceptance remains outstanding.

## Phase 71 — Open Workspace Readability Baseline (2026-12-15)
- Increased the shared typography scale: body/control text 14pt, panel text 16pt, page titles 20pt and brand text 28pt.
- Raised global input control sizing and padding so typing fields are easier to locate and read.
- Added minimum button width/height to reduce clipped navigation/action labels and improve click targets.
- Increased minimum writing space for rich/plain text editors; added explicit label and scroll-area styling.
- Preserved user-selected palette roles through the existing theme builder.
- Added focused regression tests for readable typography, control sizing and writing-space rules.
- Verification: Python compilation passed; full automated suite 384 passed in 21.07 seconds.
- Acceptance boundary: these global style improvements need visual review on the target Windows display at the user's actual scaling/resolution. Individual complex screens may still need targeted layout work after testing.


## Phase 72 — Department Layout Audit & Splitter Repair

- Added shared post-build layout normalization for nested department splitters.
- Splitter panes can shrink with the available workspace width and remain user-resizable.
- Preserved per-page stretch ratios, scrollable page viewports, tab scroll controls, and existing feature wiring.
- Added `docs/PHASE72_LAYOUT_AUDIT.md` with scope, source findings, changes, and required Windows visual acceptance.
- Validation: see the Phase 72 test run packaged with this release. Windows visual acceptance is still outstanding.

## Phase 73 — Consolidated workspace completion
- Applied a broader shared splitter normalization across all six top-level workspaces, clearing inherited group-box minimum widths while preserving control-level sizing.
- Made Lyrics Studio's song editor expand with its pane rather than stopping at a fixed 240 px height.
- Made Announcements' message editor expandable and placed its details form and poster preview in a vertically adjustable splitter so both remain available in one workspace.
- Retained scrollable department viewports and existing feature/data wiring.
- See `docs/PHASE73_CONSOLIDATED_WORKSPACE_COMPLETION.md` for scope and Windows acceptance limits.

## Phase 74 — Batch 1 progress (2026-12-15)

- Added fail-closed live translation mode policy shared by operator and audience delivery.
- No-translation mode now disables the operator live translation control, clears stale translated previews, invalidates in-flight translation jobs, blocks new operator translations, and discards late results.
- Added five regression tests for mode policy and UI enforcement.
- Verification: compileall passed; full suite 397 passed.
- Windows GUI/microphone acceptance remains to be completed on the target Windows machine.
- Detailed scope and limitations: `PHASE74_BATCH1_PROGRESS.md`.

## Phase 75 — Spoken Scripture Resolution Integration (2026-12-15)

- Live spoken-reference lookup now prioritizes the Bible edition selected by the operator, then compares other installed editions.
- Explicit results preserve transcript evidence and individual verified verse-range contents.
- Duplicate thematic suggestions for the same explicit passage and edition are suppressed.
- All scripture suggestions remain operator-reviewed; nothing is auto-projected.
- Verification: compileall passed; full project suite 405 passed; packaged ZIP integrity passed.
- Windows microphone/GUI acceptance and edition-specific licence review remain outstanding.
- Detailed scope and boundaries: `PHASE75_BATCH1_SPOKEN_SCRIPTURE_INTEGRATION.md`.
