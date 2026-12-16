# K2VORA Phase 90 — Release, AI and sharing status

## Release identity
- Product: K2VORA
- Release: 0.68.0
- Platform target: Windows 10/11 x64
- Distribution format: Windows installer (Inno Setup) and portable project ZIP.

## Included capabilities
- The application remains a single PySide6 desktop program.
- Local Vosk transcription is the no-API-key voice path. The speech model is downloaded and verified from inside Voice & Language Studio, then retained locally.
- Scripture-reference detection uses the local Bible library and requires operator approval before projection.
- Online OpenAI transcription and generative assistant features remain optional cloud capabilities. They are not model weights bundled in this installer and are not silently represented as offline AI.
- The OpenAI API key is not required for local Vosk transcription. API billing is separate from ChatGPT subscriptions.

## ChatGPT sign-in / plan connection
The official Sign in with ChatGPT feature has a supported open-source integration path and limited commercial availability. It is not a general-purpose OAuth login that any commercial desktop app can enable without registration/eligibility. Do not ship a fabricated sign-in button or collect ChatGPT passwords. K2VORA must use the official OAuth flow after the project has a registered/eligible client. A user's connection must be stored securely on that user's device and shared across K2VORA departments, never shared across different customers.

## Sharing and deployment
This package is ready to build into a Windows installer using `build_windows_installer.bat`. The installer can be uploaded to a public HTTPS release location (for example, a project release page or the product's hosting account). A QR code can then point to that stable HTTPS download page. A QR code is only a pointer; it does not host or distribute the software itself.

No public K2VORA hosting account, domain, release repository, or download URL is configured in this project. Therefore this release cannot truthfully include a working public download QR/link yet. Do not distribute a local `sandbox:` link as a customer-facing software download.

## Build on Windows
1. Install Python 3.11/3.12 x64 and Inno Setup 6.
2. Extract the project folder.
3. Run `repair_k2vora_environment.bat` if creating a fresh environment, then `build_windows_installer.bat`.
4. The installer is emitted in `release/` when ISCC is installed and on PATH.
5. Test install, launch, microphone permission, offline model installation, Bible import, and uninstall on a clean Windows account before public distribution.

## Data and security
- Keep church profiles, Bible imports, media, and session data outside the application install directory where possible.
- Never embed a shared OpenAI API key in a public installer.
- Each user must authorize their own account or the product owner must provide a properly secured, metered service backend with clear privacy and billing terms.
