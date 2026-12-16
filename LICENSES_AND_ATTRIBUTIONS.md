# Licences and attributions

K2VORA source code is project-specific. Five third-party Bible editions are bundled; see `assets/bibles/README_AND_LICENCES.md` for their source, attribution, licence terms and checksums. No Tajik speech model weights are bundled.

Python dependencies:
- PySide6 / Qt: LGPLv3, GPLv3 or commercial licensing options; comply with the selected distribution terms and Qt notices.
- OpenCV: Apache License 2.0.
- sounddevice: MIT.
- NumPy: BSD.
- Pillow: HPND/PIL licence.
- Vosk (optional): Apache License 2.0; model licences vary by model.
- Argos Translate (optional): MIT; translation package/model licences may differ.

FFmpeg is a separate executable with build-dependent LGPL/GPL licensing. Use a compliant build and include its notices when redistributing. Windows camera drivers, capture-card software and other hardware utilities retain their vendors' own licences.

Verify current licence texts and redistribution obligations for every dependency, binary and language model included in any release.
