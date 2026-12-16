# K2VORA Bible & Live Ministry Studio

> **Source recovery notice (16 December 2026):** The historical application source files described in the phase notes are not present in this repository snapshot. A separate branch named `rebuild-from-spec` is rebuilding the application from the available specifications. The existing phase descriptions below are historical project notes, not proof that those modules are currently present in this recovery branch. See [SOURCE_RECOVERY_NOTICE.md](SOURCE_RECOVERY_NOTICE.md) and [RECOVERY_STATUS.md](RECOVERY_STATUS.md).

## Current recovery build

The recovery branch currently contains:
- A Python package and PySide6 desktop entry point.
- A local SQLite Bible library.
- Import support for licensed USFM/SFM, ZIP-of-USFM, JSON and CSV files.
- Bible text search and passage retrieval.
- Initial unit tests and a Windows CI build workflow.

The camera/live-production system, graphics and lyrics workspaces, audio mixer, speech recognition, translation, AI sermon tools, public portal, remote video hosting and installer publishing have **not yet been recovered into the source tree**. Do not rely on the historical feature descriptions below for this branch until each feature has been restored and tested.

## Start the recovery build

1. Install 64-bit Python 3.11 or newer.
2. Install the dependencies with `python -m pip install -r requirements.txt`.
3. Run `python -m k2vora`.

The local database is stored in `%USERPROFILE%\K2VORA\studio.db` on Windows, or `~/K2VORA/studio.db` on other systems. Set `K2VORA_DATA_DIR` to choose another data folder.

## Bible edition rights

K2VORA imports Bible editions supplied by the operator. Import, store and display only editions whose licence or permission covers the intended use. No copyrighted Bible text is downloaded or bundled by this recovery step. Preserve each edition's licence and attribution information.

## Historical project notes

The remainder of this README preserves earlier project documentation for reference. Those descriptions must be reconciled with recovered source code and acceptance tests before being treated as implemented functionality.
