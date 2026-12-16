# K2VORA Phase 94 — AI performance and remote publishing

## AI performance improvements

- Added `BibleSemanticAssistant.analyze_online_fast()` as a local-first analysis path.
- When the installed Bible corpus already yields candidate verses, K2VORA now makes one cloud AI request instead of first asking for concept expansion and then making a second analysis request.
- If local retrieval finds no candidates, it falls back to the existing multilingual concept-expansion flow.
- The AI is constrained to references and verse text returned by the installed Bible corpus; output is checked against that allow-list before display.
- Structured Responses API calls now cap output at 1,100 tokens and set `store: false`.

This improves the common Bible-study path, but does not establish a universal 3x speed or capability claim. Actual speed depends on the laptop, microphone, Vosk model, network, provider latency, selected AI model and installed Bible corpus. The app still needs end-to-end timing on the target Windows laptop before publishing performance claims. This change does not install a new local large language model or make cloud AI available without an authorized connection.

## Public software download

1. Sign in or create a GitHub account.
2. Create a **public** repository named `K2VORA`.
3. Upload the project source from this archive. Do not upload API keys, private publisher correspondence, personal data, or local database files.
4. In repository Settings → Pages, enable the configured GitHub Pages workflow. GitHub documents publishing with GitHub Actions and public repository availability on GitHub Free: https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site
5. Run the Windows build workflow. Inspect its test and installer artifacts. Only publish a release after a successful Windows build and a real Windows installation test.
6. Publish the installer under Releases and point the download QR to the stable release/download page, not a temporary workflow artifact.

## Remote live video

The QR must point to a public HTTPS viewer page. The broadcaster must send video to a reachable streaming provider; a QR code does not carry video and a LAN address is not remotely reachable.

A managed option is Cloudflare Stream Live: create a Live Input, configure K2VORA/OBS with its RTMPS ingest URL and secret stream key, then use the provider's player/HLS playback address in the public church viewer page. Keep ingest keys private and never encode them in a QR or public page. Cloudflare's official steps: https://developers.cloudflare.com/stream/stream-live/start-stream-live/ and viewer playback: https://developers.cloudflare.com/stream/stream-live/watch-live-stream/ . This service is paid; review current pricing before enabling it.

A lower-setup alternative is to broadcast to a supported public streaming platform and embed its public/unlisted player in the church viewer page. Confirm platform privacy, embedding, copyright and account rules before use.

## What still requires account-owner action

K2VORA cannot create accounts, accept terms, enter payment details, create a GitHub repository under the owner's identity, or provision a Cloudflare account without the owner's authenticated authorization. No public domain, repository, cloud streaming account, installer release, or working public QR URL is claimed by this source package.
