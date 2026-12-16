# K2VORA Phase 93 — Separate download and live-viewer QR codes

Version: 0.70.0

## Implemented

- Added a dedicated QR destination helper for the church live-viewer route (`/live`).
- The congregation-facing QR in Ministry → Phone Audience now opens the live-service page, not the general portal home.
- Added a separate **SAVE LIVE VIEWER QR IMAGE** action and destination preview. The QR can be imported into Graphics Studio / Media & Playout for display during a service.
- Kept the software-distribution QR separate in Network & Distribution. It encodes only the HTTPS installer/download URL configured by the operator.
- Both QR images use high error correction, print-friendly sizing, and PNG output.
- Added `qrcode[pil]` to required installer dependencies so QR generation is available in the packaged app.
- Added tests for live route construction, invalid destinations, and QR image generation.

## Important deployment boundary

The live-viewer service can be reached on the church LAN when the host PC and viewers share the network and the Windows firewall allows the service. For people watching from outside the church, the church still needs a publicly reachable HTTPS host, reverse proxy, or secure tunnel that forwards to the K2VORA portal. The software cannot manufacture public internet hosting from a local PC.

The software download QR is generated only after a real public HTTPS download/page URL is configured. The public download page and installer must actually be deployed and verified before that QR is distributed. A QR code stores a URL; it does not host a website or installer.

## Validation

- Source compile and complete unit-test suite run as part of this phase package.
- Windows installer must be built by the Windows release workflow and tested on a clean Windows PC. This Linux environment cannot certify the Windows executable or your church's projector/network setup.

## Current external publishing status

No GitHub repository, GitHub Pages deployment, public release URL, or Windows installer EXE can be truthfully marked published from this source-only workspace. Those actions require an authenticated project-owner repository and a successful Windows CI run. The desktop app now generates the two distinct QR images from real configured destinations; it deliberately does not fabricate a public download URL.
