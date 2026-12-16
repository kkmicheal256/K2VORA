# K2VORA Bible & Live Ministry Studio

> **Source recovery notice (16 December 2026):** The historical application source files described in the phase notes are not present in this repository snapshot. A separate branch named `rebuild-from-spec` is rebuilding the application from the available specifications. The existing phase descriptions below are historical project notes, not proof that those modules are currently present in this recovery branch. See [SOURCE_RECOVERY_NOTICE.md](SOURCE_RECOVERY_NOTICE.md) and [RECOVERY_STATUS.md](RECOVERY_STATUS.md).

## Current recovery build

The recovery branch currently contains:
- A PySide6 desktop entry point and local SQLite Bible library with licensed USFM/SFM, ZIP, JSON and CSV import, search and passage retrieval.
- Procedurally generated animated graphics scenes, editable text/layout templates, transitions and a separate program-output window.
- A media import window that copies image/video assets into the local K2VORA media library.
- OpenCV simultaneous multi-camera capture (up to four detected devices) with operator-controlled camera switching with independent preview and program sources, TAKE PREVIEW TO PROGRAM handoff, and live fade, wipe-left, wipe-right and soft-reveal transitions.
- Importable image/video media library, editable lyrics/text overlays and Bible verse-to-program output.
- Multi-input microphone mixer with per-input gain, mute, pan, peak metering and speaker monitoring.
- An FFmpeg RTMP/RTMPS output path with a separate localhost PCM-audio transport, AAC audio encoding, bounded audio queue and mixed microphone input when audio devices are running.
- Church profile setup, local public-portal/QR generation, and Windows CI packaging workflow.

These are recovery-build capabilities, not a completed broadcast appliance. The new audio/video muxing path still requires real-device and live-provider acceptance testing for clock drift, audio-device compatibility, encoder/network failures and long-running stability. Camera transition effects are implemented in the source but still require multi-camera hardware acceptance testing. Remote portal hosting, public download hosting, production AI/translation providers, and a signed Windows installer/release still require implementation and acceptance testing. Streaming requires FFmpeg installed on the operator's computer and a valid RTMP/RTMPS destination.

## Start the recovery build

1. Install 64-bit Python 3.11 or newer.
2. Install the dependencies with `python -m pip install -r requirements.txt`.
3. Run `python -m k2vora`.

The local database is stored in `%USERPROFILE%\K2VORA\studio.db` on Windows, or `~/K2VORA/studio.db` on other systems. Set `K2VORA_DATA_DIR` to choose another data folder.

## Bible edition rights

K2VORA imports Bible editions supplied by the operator. Import, store and display only editions whose licence or permission covers the intended use. No copyrighted Bible text is downloaded or bundled by this recovery step. Preserve each edition's licence and attribution information.

## Historical project notes

The remainder of this README preserves earlier project documentation for reference. Those descriptions must be reconciled with recovered source code and acceptance tests before being treated as implemented functionality.
