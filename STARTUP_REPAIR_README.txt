K2VORA PHASE 89 — BUILT-IN VOICE UPDATE

1. Close K2VORA.
2. Extract the entire ZIP to a normal folder.
3. Double-click REPAIR_BUILT_IN_VOICE.bat.
4. It updates app.py and speech.py in the installation folder identified in your latest startup log.
5. K2VORA will be launched after replacement.
6. In K2VORA, open Voice & Language Studio and click INSTALL ENGLISH OFFLINE VOICE MODEL · 40 MB.
7. Select Offline · Vosk and the installed English model, then start listening.

The model download needs internet once. After it is installed, English speech transcription and Bible-reference matching run locally. No OpenAI account or API key is needed for this local voice path.

This update does not delete the K2VORA data folder or Bible database. Close the application before applying it.

If your installation folder differs from the latest log path, edit TARGET near the top of REPAIR_BUILT_IN_VOICE.bat to the correct k2vora folder before running it.
