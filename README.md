# OpenCode Preview for AltStore Classic

[![AltStore Classic — Add Source](https://img.shields.io/badge/AltStore_Classic-Add_Source-35A56F?style=flat-square)](https://altstore.io/source/mocki-toki.github.io/opencode-altstore/source.json)
[![Publish workflow](https://github.com/mocki-toki/opencode-altstore/actions/workflows/preview.yml/badge.svg)](https://github.com/mocki-toki/opencode-altstore/actions/workflows/preview.yml)

Unofficial preview builds of [OpenCode Mobile](https://github.com/anomalyco/opencode-mobile) for iPhone. Install the preview alongside the App Store version and try experimental features such as switching between Build, Plan, and other primary agents in a session.

**[Add to AltStore](https://altstore.io/source/mocki-toki.github.io/opencode-altstore/source.json)** · **[Source JSON](https://mocki-toki.github.io/opencode-altstore/source.json)** · **[Releases](https://github.com/mocki-toki/opencode-altstore/releases)**

> [!NOTE]
> The public source can be added now. It will list OpenCode Preview after the first build ships from the [upstream iOS migration](https://github.com/anomalyco/opencode-mobile/pull/137).

## Install on iPhone

Requires **iOS 26+**, **AltStore Classic**, and an OpenCode V2 server.

1. Open **Add to AltStore** on your iPhone. You can also paste the **Source JSON** URL into **AltStore Classic → Sources → +**.
2. Once a build is available, install **OpenCode Preview** from the source and pair it with your OpenCode server.
3. To switch agents, turn on **Settings → Experimental → Composer → Agent Selection**. The picker appears next to the model selector in the chat composer.

Moving from the local preview source? Install from the public source over the existing preview using the same AltStore account. Confirm that your pairing and settings survived before removing the local source.

The preview does not use the official push relay or feedback service. Extensions may have limited functionality after AltStore re-signs the app.

## Build locally

Use a clean checkout pinned to an exact upstream commit, Xcode 27.2 with the iOS device SDK, and an unused build number. Install Metal Toolchain if it is missing:

```sh
xcodebuild -downloadComponent MetalToolchain
./build-preview.sh /path/to/opencode-mobile 7
```

The IPA and SHA-256 checksum go in `dist/`. AltStore signs the IPA with your account. To host a private source, serve the IPA and `opencode-preview.png` from an HTTPS directory, run `python3 update-source.py <ipa> <base-url> <ISO-8601-date>`, and publish the resulting `source.json` last.

## How public updates work

[GitHub Actions](.github/workflows/preview.yml) checks upstream `dev` daily at 03:23 UTC once `OPENCODE_IOS_BASE_SHA` is set to the verified migration commit. It builds only when the `ios/` tree or upstream license changes. Each IPA is published with its checksum and notices to GitHub Releases. The workflow verifies the downloaded IPA before updating the catalog on Pages. Previous versions keep their original URLs.

For a different repository, set **Settings → Pages → Source → GitHub Actions** before running the workflow.
