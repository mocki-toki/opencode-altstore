# OpenCode Preview for AltStore Classic

Local tools for building the iOS app from a pinned `anomalyco/opencode-mobile`
commit. OpenCode Preview has its own bundle identifier
(`com.mockitoki.opencode.preview`) and is not an official Anomaly build.

## Build on a Mac

Use a clean checkout and Xcode with the iOS device SDK. The first personal
preview targets [PR #137](https://github.com/anomalyco/opencode-mobile/pull/137)
at `8ef785cc7dec4c40e2d2c120013e2f46ea43d9e8` while the iOS migration is pending.
Use a pinned `dev` commit once the migration has landed.
Install Xcode's optional Metal Toolchain once with
`xcodebuild -downloadComponent MetalToolchain` if it is missing.

```sh
./build-preview.sh /path/to/opencode-mobile 5
```

Artifacts go to `dist/`. The package is ad-hoc signed before AltStore signs it
with your own account. The build uses the committed Swift package pins and
allows their build macros for this invocation without changing global Xcode
preferences. It leaves `APP_STORE` off, so **Settings →
Experimental → Agent Selection** enables Build/Plan in the composer. It does
not use the upstream push relay or feedback credentials. Extensions are bundled
without the upstream signing capabilities; shared storage and system
integrations have not been verified for this distribution.

## Stage a source

Copy the IPA and `opencode-preview.png` to an HTTPS directory that the iPhone can
reach. Run the command locally and publish the resulting `source.json` last:

```sh
python3 update-source.py dist/OpenCode-Preview-3-8ef785cc.ipa \
  https://your-host/preview "$(date -u +%FT%TZ)"
```

Add that directory's `source.json` URL in **AltStore Classic → Sources**.
Install build 3 from this catalog and pair it. Then stage build 4 with the same
bundle ID and an incremented build number. Confirm AltStore shows **Update** and
that pairing survives. The installer and the updater should use the same
AltStore account and extension selection.

For this update test, you can rerun `build-preview.sh` with the same checkout
and the next unused build number. Xcode can reuse the compiled app; packaging
stamps a new version without changing the app's identity.

## Before enabling scheduled publishing

Installation, manual updates, and updates from the local Classic source were
verified on a real iPhone.

[Publish OpenCode Preview](.github/workflows/preview.yml) is gated by the
`OPENCODE_IOS_BASE_SHA` repository variable. Once Upstream iOS has migrated, set
it to the verified migration commit on `anomalyco/opencode-mobile:dev` and
select **GitHub Actions** as the repository's Pages publishing source. Leave
the variable unset to disable app builds. A manual run can still publish an
empty catalog on Pages while there are no public releases.

The workflow checks `dev` every day at 03:23 UTC and accepts manual runs. It
pins the exact upstream SHA, builds on the Xcode 27 Apple Silicon runner only
when the `ios/` tree or root license changes, and starts the public catalog at
build 7. Released binaries and their notices are on GitHub Releases. Pages
hosts the catalog at `https://<owner>.github.io/<repository>/source.json`.
The workflow verifies the published IPA's SHA‑256 before deploying the new
catalog; a failed deployment can retry from the same release without building
again. Previous builds keep their original URLs.
