#!/bin/bash
set -euo pipefail

if [[ $# != 2 || ! "$2" =~ ^[1-9][0-9]{0,3}$ ]]; then
  echo "Usage: $0 <pinned opencode-mobile checkout> <build number: 1–9999>" >&2
  exit 2
fi

root="$(cd "$(dirname "$0")" && pwd)"
checkout="$(cd "$1" && pwd)"
build_number="$2"
derived_data="${PREVIEW_DERIVED_DATA:-$root/.build}"
sha="$(git -C "$checkout" rev-parse HEAD)"
if [[ -n "$(git -C "$checkout" status --porcelain)" ]]; then
  echo "Use a clean upstream checkout so the build can be traced to $sha." >&2
  exit 1
fi

cd "$checkout/ios"
unset APP_STORE HOT_RELOAD
scripts/ensure-project.sh
xcodebuild -project OpenCode.xcodeproj -scheme OpenCode -configuration Release \
  -destination 'generic/platform=iOS' -derivedDataPath "$derived_data" \
  -onlyUsePackageVersionsFromResolvedFile -skipMacroValidation -jobs "${BUILD_JOBS:-6}" \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO DEVELOPMENT_TEAM= \
  BELLHOP_REPORT_KEY= NOTIFY_RELAY_URL= build
set --
if [[ -f "$checkout/LICENSE" ]]; then
  mkdir -p "$root/dist"
  notices="$root/dist/NOTICES.txt"
  python3 "$root/collect-notices.py" "$checkout" "$derived_data" "$notices"
  set -- --notices "$notices"
fi
python3 "$root/package-preview.py" "$derived_data/Build/Products/Release-iphoneos/OpenCode.app" \
  "$root/dist" "$build_number" "$sha" "$@"
