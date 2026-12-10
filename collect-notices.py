#!/usr/bin/env python3
"""Include the upstream and dependency notices in the IPA and its release."""

import argparse
from pathlib import Path


def is_notice(path):
    return path.is_file() and path.name.lower().startswith(
        ("license", "licence", "notice", "copying", "ofl", "authors", "patents", "third_party", "third-party")
    )


def collect(upstream, derived_data, output):
    source_packages = derived_data / "SourcePackages"
    checkouts = source_packages / "checkouts"
    packages = sorted(path for path in checkouts.iterdir() if path.is_dir())
    if not packages:
        raise SystemExit("No resolved Swift package checkouts to audit.")
    notices = [("OpenCode Mobile / LICENSE", upstream / "LICENSE")]
    for package in packages:
        files = sorted(path for path in package.iterdir() if is_notice(path))
        if not files:
            raise SystemExit(f"No top-level license or notice for Swift package: {package.name}")
        notices.extend((f"{package.name} / {path.name}", path) for path in files)

    artifacts = source_packages / "artifacts"
    for path in sorted(artifacts.glob("*/**/*.xcframework/*")):
        if is_notice(path):
            notices.append((str(path.relative_to(artifacts)), path))
    for path in sorted((upstream / "ios/Vendor").rglob("*")):
        if is_notice(path):
            notices.append((str(path.relative_to(upstream)), path))

    app = derived_data / "Build/Products/Release-iphoneos/OpenCode.app"
    for path in sorted(app.glob("*.bundle/**/*.txt")):
        if is_notice(path) or path.name.endswith("-FONT-LICENSE.txt"):
            notices.append((str(path.relative_to(app)), path))

    with output.open("w", encoding="utf-8") as file:
        file.write("OpenCode Preview — upstream and third-party notices\n")
        for label, path in notices:
            text = path.read_text(encoding="utf-8", errors="replace")
            file.write(f"\n--- {label} ---\n\n{text.rstrip()}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("derived_data", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    collect(args.upstream, args.derived_data, args.output)
