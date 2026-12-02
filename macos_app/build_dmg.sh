#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD_DIR="$ROOT/build"
APP_DIR="$BUILD_DIR/Lumina.app"
CONTENTS="$APP_DIR/Contents"
MACOS_DIR="$CONTENTS/MacOS"
RES_DIR="$CONTENTS/Resources"
DMG_STAGE="$BUILD_DIR/dmg_stage"
DMG_OUT="$BUILD_DIR/Lumina-macOS.dmg"

WP_SRC_DIR="/Users/chentable/Library/Application Support/Anki2/addons21/bubei_theme/web/wallpapers"
WP_JSON_SRC="/Users/chentable/Library/Application Support/Anki2/addons21/bubei_theme/data/wallpapers.json"
if [ ! -d "$WP_SRC_DIR" ]; then
  WP_SRC_DIR="$ROOT/bubei_theme/web/wallpapers"
fi
if [ ! -f "$WP_JSON_SRC" ]; then
  WP_JSON_SRC="$ROOT/bubei_theme/data/wallpapers.json"
fi

echo "==> [1/5] Generating standalone UI (app/Resources/ui/index.html)..."
python3 "$ROOT/macos_app/build_ui.py"

echo "==> [2/5] Preparing Lumina.app bundle structure..."
rm -rf "$APP_DIR" "$DMG_STAGE" "$DMG_OUT"
mkdir -p "$MACOS_DIR" "$RES_DIR/ui" "$RES_DIR/wordbooks" "$RES_DIR/wallpapers"

cp "$ROOT/app/Resources/ui/index.html" "$RES_DIR/ui/index.html"
cp "$ROOT/app/Resources/wordbooks/"* "$RES_DIR/wordbooks/"
cp "$WP_SRC_DIR/"*.jpg "$RES_DIR/wallpapers/"
cp "$WP_JSON_SRC" "$RES_DIR/wallpapers/wallpapers.json"
cp "$ROOT/bubei_theme/web/anki_rainbow.icns" "$RES_DIR/Lumina.icns"

cat > "$CONTENTS/Info.plist" << 'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key>
  <string>zh_CN</string>
  <key>CFBundleExecutable</key>
  <string>Lumina</string>
  <key>CFBundleIconFile</key>
  <string>Lumina</string>
  <key>CFBundleIdentifier</key>
  <string>com.gewenyuan.lumina</string>
  <key>CFBundleInfoDictionaryVersion</key>
  <string>6.0</string>
  <key>CFBundleName</key>
  <string>Lumina</string>
  <key>CFBundleDisplayName</key>
  <string>Lumina</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleShortVersionString</key>
  <string>1.1.2</string>
  <key>CFBundleVersion</key>
  <string>103</string>
  <key>LSMinimumSystemVersion</key>
  <string>13.0</string>
  <key>NSHighResolutionCapable</key>
  <true/>
  <key>NSAppTransportSecurity</key>
  <dict>
    <key>NSAllowsArbitraryLoads</key>
    <true/>
  </dict>
</dict>
</plist>
PLIST

echo "==> [3/5] Compiling native Swift binary..."
swiftc -O \
  "$ROOT/macos_app/Sources/FSRS.swift" \
  "$ROOT/macos_app/Sources/EdgeTTS.swift" \
  "$ROOT/macos_app/Sources/Database.swift" \
  "$ROOT/macos_app/Sources/DictAndImporter.swift" \
  "$ROOT/macos_app/Sources/App.swift" \
  -framework AppKit \
  -framework WebKit \
  -framework CoreImage \
  -framework Carbon \
  -framework AVFoundation \
  -framework Vision \
  -framework PDFKit \
  -framework CryptoKit \
  -framework UniformTypeIdentifiers \
  -lsqlite3 -lz \
  -o "$MACOS_DIR/Lumina"

echo "==> [4/5] Ad-hoc signing Lumina.app..."
codesign --force --deep --sign - "$APP_DIR"
codesign --verify --deep --strict "$APP_DIR"

echo "==> [5/5] Packaging Lumina-macOS.dmg..."
mkdir -p "$DMG_STAGE"
cp -R "$APP_DIR" "$DMG_STAGE/Lumina.app"
ln -s /Applications "$DMG_STAGE/Applications"
hdiutil create -volname "Lumina" -srcfolder "$DMG_STAGE" -ov -format UDZO "$DMG_OUT"
rm -rf "$DMG_STAGE"

echo "==> Done!"
du -sh "$APP_DIR" "$DMG_OUT"
