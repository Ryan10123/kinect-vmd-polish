#!/bin/sh
# Build a .deb for Kinect VMD Polish (Debian/Ubuntu/Mint).
# Usage: packaging/build-deb.sh [version]   (default: from script)
set -eu
cd "$(dirname "$0")/.."
VERSION="${1:-$(python3 -c "import re;print(re.search(r'VERSION = \"([^\"]+)\"',open('kinect-vmd-polish.py',encoding='utf-8').read()).group(1))")}"
ROOT="$(mktemp -d)"
trap 'rm -rf "$ROOT"' EXIT
chmod 755 "$ROOT"
mkdir -p "$ROOT/DEBIAN" "$ROOT/usr/bin" "$ROOT/usr/share/applications" "$ROOT/usr/share/doc/kinect-vmd-polish"
chmod 755 "$ROOT/DEBIAN"
cp kinect-vmd-polish.py "$ROOT/usr/bin/kinect-vmd-polish"
chmod 755 "$ROOT/usr/bin/kinect-vmd-polish"
# Ensure a python3 shebang for direct execution.
head -1 "$ROOT/usr/bin/kinect-vmd-polish" | grep -q '^#!' || \
  sed -i '1i #!/usr/bin/env python3' "$ROOT/usr/bin/kinect-vmd-polish"
cat > "$ROOT/usr/share/applications/kinect-vmd-polish.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Kinect VMD Polish
Comment=Clean up Kinect motion capture for MikuMikuDance
Exec=kinect-vmd-polish
Terminal=false
Categories=Graphics;AudioVideo;
EOF
cp README.md CHANGELOG.md "$ROOT/usr/share/doc/kinect-vmd-polish/" 2>/dev/null || true
cat > "$ROOT/DEBIAN/control" <<EOF
Package: kinect-vmd-polish
Version: $VERSION
Section: graphics
Priority: optional
Architecture: all
Depends: python3 (>= 3.9), python3-tk
Maintainer: Ryan10123
Description: Clean up Kinect motion capture for MikuMikuDance
 Fixes jitter, feet under the floor, frozen sections, and
 bent-knee crouching in .vmd motion files, with an Auto mode
 that picks settings for you. Manual adjustment may be
 required for optimal results.
EOF
find "$ROOT" -type d -exec chmod 755 {} +
chmod 755 "$ROOT/usr/bin/kinect-vmd-polish"
dpkg-deb --build --root-owner-group "$ROOT" "kinect-vmd-polish_${VERSION}_all.deb"
echo "Built kinect-vmd-polish_${VERSION}_all.deb"
