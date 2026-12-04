#!/usr/bin/env bash
# Builds "Hackatime Guard.app" and a drag-to-Applications .dmg.  Run ON a Mac:  ./build_macos.sh
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .buildenv
source .buildenv/bin/activate
pip install -q -r requirements-build.txt dmgbuild

# .icns from the PNG (uses tools that ship with macOS)
rm -rf build/icon.iconset && mkdir -p build/icon.iconset
for s in 16 32 128 256 512; do
  sips -z $s $s assets/icon.png --out "build/icon.iconset/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) assets/icon.png --out "build/icon.iconset/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns build/icon.iconset -o build/icon.icns

pyinstaller --noconfirm --clean --windowed --name "Hackatime Guard" \
  --icon build/icon.icns --osx-bundle-identifier com.hackatimeguard.app \
  --add-data "dashboard.html:." --collect-data tzdata --collect-data certifi \
  guard.py

# Ad-hoc sign so Apple-silicon Macs will run it (a paid Developer ID would remove the warning entirely)
codesign --force --deep -s - "dist/Hackatime Guard.app"

# Drag-and-drop DMG: app on the left, Applications shortcut on the right, arrow background
rm -f dist/HackatimeGuard.dmg
dmgbuild -s dmg_settings.py -D app="dist/Hackatime Guard.app" "Hackatime Guard" dist/HackatimeGuard.dmg
echo
echo "Done:  dist/HackatimeGuard.dmg"
