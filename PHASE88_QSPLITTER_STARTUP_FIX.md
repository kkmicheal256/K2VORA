# Phase 88 — PySide6 QSplitter startup fix

The startup log from the Windows installation `K2VORA_App_Repair_20933_20099` showed that `Studio.configure_workspace_layouts()` called `QSplitter.stretchFactor(index)`. PySide6 exposes `setStretchFactor()` but does not expose that getter, causing an AttributeError during window construction.

The code now checks the child widget's QSizePolicy stretch on the splitter's active axis (`horizontalStretch()` or `verticalStretch()`). It sets a default stretch of 1 only when the child has no stretch configured, preserving existing non-zero settings.

Validation in the packaged source environment:
- `python -m py_compile k2vora/app.py k2vora/voice_modes.py k2vora/speech.py` — passed.
- `PYTHONPATH=. pytest -q` — 419 passed.

The Windows machine's GUI startup has not been run from this environment. The camera DSHOW warnings in the supplied log are separate from this crash and should be diagnosed only if camera capture itself fails after startup.
