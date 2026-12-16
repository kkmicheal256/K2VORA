# K2VORA Phase 74 — Bible Intelligence and Voice Mode Reliability

## Scope delivered in this update

This is the first integrated implementation update for Batch 1 (AI Bible Intelligence + Advanced Voice Recognition and Translation). It builds on the existing Phase 73 Bible and speech systems rather than replacing them.

### Live translation mode enforcement

- Added a shared, fail-closed policy in `k2vora/voice_modes.py`.
- Multilingual mode permits translation; single-language / unknown modes do not.
- Selecting **No translation · Single language** now disables the operator's live-translation checkbox, unchecks it, clears any stale translated preview, and invalidates in-flight operator and phone translation jobs.
- The operator translation entry point checks the mode before starting work.
- A late translation result is discarded if the mode has changed.
- Phone audience publishing continues to send original recognized phrases in single-language mode, without translated captions or translated audio.
- Switching back to multilingual mode re-enables the live translation control.

### Existing Batch 1 foundation retained

The project already includes local Bible edition import/search, USFM parsing, explicit spoken Bible reference detection (including English, Luganda and Kiswahili aliases/numbers), local verse-range resolution, offline semantic retrieval, optional grounded online semantic analysis, microphone recovery, phrase-level language hints, and live transcription providers. These existing systems were retained.

## Verification

- `python -m compileall -q k2vora tests` — passed.
- Focused voice-mode and Bible reference/resolution tests — 27 passed.
- Full test suite — 397 passed.
- The initial bare `pytest` launcher resolved stale external test paths in this environment; rerunning with the project root explicitly on `PYTHONPATH` via `python -m pytest` collected and passed the actual extracted project suite.

## Remaining acceptance work

- Run the Windows PySide6 GUI with the user's actual microphone and selected ASR provider.
- Verify the desired language/model is installed and supported by the selected recognition provider; language names in the catalogue do not imply a tested ASR model.
- Test live translation with configured translation models/API credentials, then switch to No translation during an active session and confirm no translated output is produced.
- Confirm imported Bible edition licensing and attribution notices before redistribution; K2VORA does not add unlicensed Bible text.

This update does not claim that every language has a working recognizer or translator, nor that online AI/translation works without configured credentials and connectivity.
