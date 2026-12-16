# K2VORA public project setup

This repository now contains a static project site and automated Windows release workflows. They become public only after the owner creates a GitHub repository and pushes this project.

## One-time owner setup
1. Create a public GitHub repository named `K2VORA` under the `KKVisionStudios` GitHub account (or change the two repository links in `site/index.html` to the actual owner/repository).
2. Push this project to the repository's `main` branch.
3. In repository Settings → Pages, set **Build and deployment** to **GitHub Actions**.
4. The `Publish K2VORA project website` workflow will publish the project page. Its expected address is `https://kkvisionstudios.github.io/K2VORA/` only if the account/repository names match exactly and Pages is enabled.
5. To build a Windows installer, open Actions → **Build K2VORA Windows release** → Run workflow. For a tagged public release, create and push a tag such as `v0.70.0`; the workflow builds the installer and attaches it to a GitHub Release.
6. Once the real page is live, create a QR code that points to the stable project page or latest-release page. Do not print a QR code until the URL has been opened and verified.

## Release safety
- The workflow builds on a Windows runner; a Linux development container cannot certify the Windows GUI installer.
- Test the resulting EXE on a clean Windows 10/11 x64 machine before distributing it.
- Never commit API keys, OAuth client secrets, signing certificates or private permission correspondence.
- A GitHub repository must actually be created and the workflows run successfully before claiming the site or installer is published.
