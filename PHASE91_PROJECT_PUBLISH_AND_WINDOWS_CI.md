# K2VORA Phase 91 — Project publishing and Windows release automation

Release source remains version 0.68.0. This phase adds the project-publishing and release automation that can be prepared without owning the remote account.

## Added
- `site/index.html`: responsive public project landing page describing K2VORA and linking to the project repository/latest release.
- `.github/workflows/project-site.yml`: GitHub Pages deployment workflow.
- `.github/workflows/windows-release.yml`: Windows runner workflow that installs Python dependencies and Inno Setup, runs the project build, verifies the EXE, stores the installer artifact and attaches it to tagged GitHub releases.
- `PUBLISH_K2VORA_PROJECT.md`: exact one-time repository and Pages setup instructions.
- Updated `build_windows_installer.bat`: dependency installation, Python version check, source compilation, automated test gate, PyInstaller freeze, Inno Setup compilation and SHA-256 output.

## Verification in this environment
- Python source compilation: passed.
- Automated tests: 349 passed.
- The Windows installer itself was not built here: this environment is Linux, and Windows GUI/runtime acceptance must happen on a Windows machine or the configured Windows CI runner.
- No GitHub repository has been created, no workflow has been run remotely, and no public website/download URL exists yet. A QR code is intentionally not generated until the live URL is verified.

## AI performance target
The existing application has a specialist architecture: local speech recognition where a compatible model is installed, local Bible/reference retrieval, and optional cloud generative AI. It is not accurate to claim a universal model is already three times faster or stronger than ChatGPT. Future performance claims must be based on a repeatable benchmark suite across reference detection latency, transcript turnaround, Bible retrieval accuracy, response latency, and task completion quality on named hardware and model settings.

## Remaining owner-controlled steps
1. Create the public GitHub repository and push this source tree.
2. Enable GitHub Pages using GitHub Actions.
3. Run the Windows release workflow and test its installer on a clean Windows machine.
4. Publish a version tag after acceptance testing.
5. Verify the public page/release URL, then create the QR code for that stable URL.

No account passwords, access tokens, API keys or private licensing documents should be sent in chat or committed to this repository.
