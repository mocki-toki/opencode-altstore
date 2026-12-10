#!/usr/bin/env python3
"""Update a Classic source after its IPA is available at the specified base URL."""

import argparse
import hashlib
import json
import os
import plistlib
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import quote, urlsplit


def update_source(ipa, base_url, download_base_url, date):
    with zipfile.ZipFile(ipa) as archive:
        root = "Payload/OpenCode.app/Info.plist"
        app = plistlib.loads(archive.read(root))
        plists = [app, *(
            plistlib.loads(archive.read(path)) for path in archive.namelist()
            if path.startswith("Payload/OpenCode.app/PlugIns/") and path.endswith(".appex/Info.plist")
        )]
        privacy = {
            key: value for info in plists for key, value in info.items()
            if key.startswith("NS") and key.endswith("UsageDescription")
        }

    manifest = ipa.parent / "source.json"
    icon = ipa.parent / "opencode-preview.png"
    if not icon.is_file():
        raise SystemExit(f"Missing catalog icon: {icon}")
    source = json.loads(manifest.read_text()) if manifest.exists() else {
        "name": "Unofficial OpenCode Previews",
        "subtitle": "Device builds for AltStore Classic",
        "apps": [],
        "news": [],
        "featuredApps": [],
    }

    identifier = app["CFBundleIdentifier"]
    if identifier != "com.mockitoki.opencode.preview":
        raise SystemExit(f"Unexpected app bundle identifier: {identifier}")
    listing = next((entry for entry in source["apps"] if entry["bundleIdentifier"] == identifier), None)
    if listing is None:
        listing = {"bundleIdentifier": identifier, "versions": []}
        source["apps"].append(listing)
        source["featuredApps"].append(identifier)

    version = app["CFBundleShortVersionString"]
    build = app["CFBundleVersion"]
    if any(int(entry["buildVersion"]) >= int(build) for entry in listing["versions"]):
        raise SystemExit(f"Build {build} must exceed every build already published.")
    if listing.get("iconURL") and not listing["iconURL"].startswith(f"{base_url}/"):
        raise SystemExit("Use the existing catalog URL or create a separate staging catalog.")

    # AltStore checks older downloads against the same app-level permissions.
    # Keep keys needed by versions that remain available in the catalog.
    previous_permissions = listing.get("appPermissions", {})
    listing.update(
        name="OpenCode Preview",
        developerName="OpenCode contributors (unofficial build by mocki-toki)",
        localizedDescription="An experimental preview of the native OpenCode V2 client for iPhone.",
        iconURL=f"{base_url}/{quote(icon.name)}",
        appPermissions={
            "entitlements": previous_permissions.get("entitlements", []),
            "privacy": {**previous_permissions.get("privacy", {}), **privacy},
        },
    )
    digest = hashlib.sha256()
    with ipa.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    listing["versions"].insert(0, {
        "version": version,
        "buildVersion": build,
        "date": date,
        "localizedDescription": f"Unofficial build from upstream commit {app['OpenCodeCommit']}.",
        "downloadURL": f"{download_base_url}/{quote(ipa.name)}",
        "size": ipa.stat().st_size,
        "sha256": digest.hexdigest(),
        "minOSVersion": app["MinimumOSVersion"],
    })
    with tempfile.NamedTemporaryFile(mode="w", dir=manifest.parent, delete=False) as file:
        json.dump(source, file, indent=2, ensure_ascii=False)
        file.write("\n")
    os.replace(file.name, manifest)
    print(manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ipa", type=Path)
    parser.add_argument("base_url", help="URL of the directory containing the IPA and its icon")
    parser.add_argument("date", help="Release date in ISO 8601 format")
    parser.add_argument("--download-base-url", help="Separate IPA location, for example a GitHub Release")
    args = parser.parse_args()
    download_base_url = args.download_base_url or args.base_url
    for value in (args.base_url, download_base_url):
        url = urlsplit(value)
        if url.scheme not in {"https", "http"} or not url.netloc or url.query or url.fragment:
            parser.error("Provide an HTTP(S) directory URL without a query or fragment.")
    update_source(args.ipa.resolve(), args.base_url.rstrip("/"), download_base_url.rstrip("/"), args.date)
