#!/usr/bin/env python3
"""Package a local device build for AltStore Classic to re-sign."""

import argparse
import hashlib
import plistlib
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

UPSTREAM_ID = "ai.opencode.mobilecode"
PREVIEW_ID = "com.mockitoki.opencode.preview"


def run(*command):
    subprocess.run(command, check=True)


def package(app, output, number, sha, notices):
    name = f"OpenCode-Preview-{number}-{sha[:8]}"
    output.mkdir(parents=True, exist_ok=True)
    ipa = output / f"{name}.ipa"
    if ipa.exists():
        raise SystemExit(f"IPA already exists: {ipa}")

    with tempfile.TemporaryDirectory(dir=output) as temp:
        stage = Path(temp)
        payload = stage / "Payload"
        payload.mkdir()
        preview = payload / "OpenCode.app"
        run("ditto", "--norsrc", "--noqtn", str(app), str(preview))
        if notices:
            shutil.copyfile(notices, preview / "OpenCode-ThirdPartyNotices.txt")
        plugins = sorted((preview / "PlugIns").glob("*.appex"))
        for bundle in [preview, *plugins]:
            path = bundle / "Info.plist"
            info = plistlib.loads(path.read_bytes())
            identifier = info["CFBundleIdentifier"]
            expected = UPSTREAM_ID if bundle == preview else f"{UPSTREAM_ID}."
            matches = identifier == expected if bundle == preview else identifier.startswith(expected)
            if not matches:
                raise SystemExit(f"Unexpected bundle identifier in {bundle.name}: {identifier}")
            info["CFBundleIdentifier"] = identifier.replace(UPSTREAM_ID, PREVIEW_ID, 1)
            info["CFBundleShortVersionString"] = f"0.1.{number}"
            info["CFBundleVersion"] = str(number)
            if bundle == preview:
                info["CFBundleDisplayName"] = "OpenCode Preview"
                info["OpenCodeCommit"] = sha[:8]
                info["OpenCodeVersion"] = f"0.1.{number}"
                info.pop("BellhopReportKey", None)
                info.pop("NotifyRelayURL", None)
            path.write_bytes(plistlib.dumps(info, fmt=plistlib.FMT_BINARY))
            profile = bundle / "embedded.mobileprovision"
            profile.unlink(missing_ok=True)

        # Sign from the inside out with no distribution entitlements. AltStore
        # replaces these ad-hoc signatures with the user's provisioning profile.
        embedded_code = [
            path for path in preview.rglob("*")
            if path.suffix in {".framework", ".dylib", ".appex"} and not path.is_symlink()
        ]
        for item in [*sorted(embedded_code, key=lambda p: len(p.parts), reverse=True), preview]:
            run("codesign", "--force", "--sign", "-", "--timestamp=none", str(item))
        run("codesign", "--verify", "--deep", "--strict", str(preview))
        executable = preview / "OpenCode"
        run("xcrun", "lipo", "-verify_arch", "arm64", str(executable))
        target = subprocess.check_output(["xcrun", "vtool", "-show-build", str(executable)], text=True)
        if not re.search(r"^\s*platform\s+IOS\s*$", target, re.MULTILINE):
            raise SystemExit(f"IPA has no iOS device executable:\n{target}")

        archive = stage / ipa.name
        # AltSign matches the first name ending in .app inside Payload.
        # AppleDouble metadata such as ._OpenCode.app can be mistaken for it.
        run("ditto", "-c", "-k", "--norsrc", "--noqtn", "--keepParent", str(payload), str(archive))
        with zipfile.ZipFile(archive) as zipped:
            paths = [Path(name) for name in zipped.namelist()]
            if any(part == "__MACOSX" or part.startswith("._") for path in paths for part in path.parts):
                raise SystemExit("IPA contains AppleDouble metadata.")
            if {path.parts[1] for path in paths if path.parts[0] == "Payload" and len(path.parts) > 1} != {preview.name}:
                raise SystemExit("IPA must have exactly one item inside Payload: OpenCode.app.")
            broken = zipped.testzip()
            if broken:
                raise SystemExit(f"Damaged IPA entry: {broken}")
        archive.rename(ipa)

        icons = sorted(preview.glob("AppIcon*.png"), key=lambda path: path.stat().st_size, reverse=True)
        if icons:
            shutil.copyfile(icons[0], output / "opencode-preview.png")

    digest = hashlib.sha256()
    with ipa.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    ipa.with_suffix(".ipa.sha256").write_text(f"{digest.hexdigest()}  {ipa.name}\n")
    print(ipa)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("number", type=int)
    parser.add_argument("sha")
    parser.add_argument("--notices", type=Path)
    args = parser.parse_args()
    if not 1 <= args.number <= 9999 or not re.fullmatch(r"[a-f0-9]{40}", args.sha):
        parser.error("Use a build number in 1–9999 and an exact upstream Git SHA.")
    package(args.app.resolve(), args.output.resolve(), args.number, args.sha, args.notices)
