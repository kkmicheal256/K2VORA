# K2VORA source recovery — status

## Recovery branch
Work is staged on the recovery branch so the existing main branch remains untouched until reviewed.

## Recovered in this step
- Python package and PySide6 desktop entry point.
- Local SQLite Bible library with edition metadata and verse storage.
- USFM/SFM text, ZIP-of-USFM, JSON and CSV import paths; Bible text search and passage retrieval.
- Generic, customer-configurable church profile storage with atomic local writes.
- Explicit audience language modes: single-language mode suppresses translation payloads; multilingual mode carries only supplied translations.
- Focused unit tests, Windows CI compile/test/Qt smoke checks and a PyInstaller development build job.

## Not yet recovered or verified
Live camera/audio production, graphics and lyrics workspaces, speech recognition, translation providers, AI sermon analysis, public portal hosting, public remote video, OAuth integrations and a signed Windows installer are not yet present in this recovered source. The church profile and language-mode foundations are not yet connected to the full historical operator interface.

## Rights
The application imports Bible files supplied by the operator. Verify permission to import, store and display each edition. No copyrighted Bible text is downloaded or bundled by this recovery step.

## Validation
The Windows GitHub Actions workflow is running on this branch. Its final result must be checked before describing the build as passing. Run python -m unittest discover -s tests -v locally for an additional check.
