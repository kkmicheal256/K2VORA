# K2VORA Bible & Live Ministry Studio

> **Source recovery notice (16 December 2026):** The historical application source files described in the phase notes are not present in this repository snapshot. A separate branch named `rebuild-from-spec` is rebuilding the application from the available specifications. The existing phase descriptions below are historical project notes, not proof that those modules are currently present in this recovery branch. See [SOURCE_RECOVERY_NOTICE.md](SOURCE_RECOVERY_NOTICE.md) and [RECOVERY_STATUS.md](RECOVERY_STATUS.md).

## Current recovery build

The `rebuild-from-spec` branch now includes the following connected desktop workflows:

- First-run administrator account, secure PBKDF2 password storage, one shared desktop sign-in and role-based tabs for administrators, operators, finance users and viewers.
- Configurable church/ministry profile and local SQLite Bible library with licensed USFM/SFM, ZIP, JSON and CSV import, search, passage retrieval and verse-to-program output.
- Embedded Bible Gateway online reader for publisher-hosted editions; access and edition availability remain controlled by Bible Gateway.
- Built-in animated graphics scenes, editable text/layout templates, transitions, program output, imported image/video assets, camera preview/program switching and lyrics overlays.
- Multi-input microphone mixer with gain, mute, pan, meters and monitoring; FFmpeg RTMP/RTMPS output for program video and microphone audio.
- Voice Recognition screen with online OpenAI Whisper transcription, offline Vosk and offline faster-whisper options, microphone capture, bounded buffering, silence filtering, overlapping speech windows, automatic/manual language selection, transcript-to-graphics and audience publishing.
- OpenAI translation into selected audience languages in Multilingual mode. Single Language / No Translation mode does not invoke the translation provider and publishes no translated text.
- Numeric Bible reference cues from recognized speech, with a control to load the reference into the local Bible selector for operator review.
- Built-in K2VORA AI assistant using the same secure OpenAI credential; AI requests are sent to OpenAI and are not processed locally.
- Ministry administration for members, departments, department roles, attendance and events; local income/expense ledger with audit records, summaries and CSV export.
- Full local data backup to ZIP, public portal and QR generation, and a responsive audience viewer with a language selector for available translations.
- Windows CI workflow that compiles, runs unit tests, checks Qt and builds a Windows installer artifact.

## Voice setup and testing

1. Start K2VORA and create the first administrator account. Use a strong password of at least 12 characters.
2. Open **Voice Recognition** and select a microphone.
3. For online recognition, enter an OpenAI API key. K2VORA attempts to store it in Windows Credential Manager; if that is unavailable, the entered key is used for the current session only.
4. Select **Online — OpenAI Whisper** and choose Automatic detection or a spoken language, then start live recognition.
5. For offline Whisper, select **Offline — Whisper**. The selected model is downloaded on first use and then cached locally; the first download requires internet access and sufficient disk space. The small model is the default. For offline Vosk, select an already downloaded and unpacked language-model folder.
6. The microphone is captured in short overlapping audio windows. Recognized text is appended to the transcript, published to the local audience data file, and can be sent to the graphics output. In Multilingual mode, choose target language codes such as `en,lg,sw`; translation requires an OpenAI key.
7. Test the microphone in a quiet room first, then test normal preaching volume, background music and a full service. Recognition quality depends on the microphone, acoustic conditions, model and language support.

## Start the application

1. Install 64-bit Python 3.11 or newer.
2. Install dependencies with `python -m pip install -r requirements.txt`.
3. Run `python -m k2vora`.

The local data folder defaults to `%USERPROFILE%\\K2VORA` on Windows or `~/K2VORA` on other systems. Set `K2VORA_DATA_DIR` to choose another folder.

## Important integration limits

- Voice recognition and translation have automated provider-mocked tests, but real microphones, real OpenAI credentials, downloaded offline models and every target language still need operator acceptance testing on the target Windows computer.
- Offline faster-whisper downloads model weights on first use; those weights are not bundled in the installer. Vosk requires a compatible unpacked model folder.
- Finance currently records and reports transactions locally. It is not connected to a bank, card processor or mobile-money gateway.
- The audience viewer and portal are generated locally. K2VORA can upload the portal folder and a selected Windows installer to an operator-provided SFTP server, and optionally synchronize each new `audience-live.json` update. You must supply a hosting account, SSH credentials/private key, and the server host key in Windows `known_hosts`; K2VORA does not provide a hosting account.
- The QR generator uses the public URLs configured by the operator; a QR code does not itself host a website or installer.
- Bible editions must be imported only where the operator's licence or permission covers the intended use. K2VORA does not bundle copyrighted Bible text.
- The Windows installer bundles an FFmpeg executable; source runs can use the bundled `imageio-ffmpeg` dependency or a system FFmpeg. Streaming still requires a valid RTMP/RTMPS destination. Audio/video synchronization, long-running stream resilience, camera compatibility and performance must be verified on the actual production hardware.

## Historical project notes

The remainder of this README preserves earlier project documentation for reference. Those descriptions must be reconciled with recovered source code and acceptance tests before being treated as implemented functionality.
