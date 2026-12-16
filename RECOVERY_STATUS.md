# K2VORA source recovery — status

## Recovery branch
Work is staged on the recovery branch so the existing main branch remains untouched until reviewed.

## Recovered in this step
- Recreated a Python package entry point.
- Added a local SQLite Bible library with edition metadata and verse storage.
- Added USFM/SFM text, ZIP-of-USFM, JSON and CSV import paths.
- Added text search and passage retrieval methods.
- Added a starter PySide6 desktop window exposing Bible import and search.
- Added focused unit tests for parsing, importing and searching.

## Not yet recovered or verified
The existing repository does not contain the historical application modules, Bible archives, assets, or tests referenced by its documentation. This step does not recreate live camera/audio mixing, streaming, translation engines, public remote video, social OAuth, or a signed Windows installer.

## Rights
The application imports user-supplied Bible files. Operators must verify permission to import, store and display each edition. No copyrighted Bible text is downloaded or bundled by this recovery step.

## Validation
Run python -m unittest discover -s tests -v from the repository root after installing requirements. Run the GUI on Windows for a separate interactive acceptance test.
