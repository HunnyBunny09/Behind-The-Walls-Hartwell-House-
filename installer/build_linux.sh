#!/usr/bin/env bash
# Builds dist/HartwellHouse-<version>.deb on Ubuntu 22.04 (works on Ubuntu 22.04+ and Debian 12+).
# Needs: Python 3.12, Node.js 22, dpkg-deb.   Usage:  bash installer/build_linux.sh 1.0.0
set -euo pipefail
VERSION="${1:-1.0.0}"
VERSION="${VERSION#v}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "1/3 Building the page (nuxt generate)"
(cd frontend && npm install && npm run generate)

echo "2/3 Bundling Python and the backend (PyInstaller)"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm --clean --distpath build/pyinstaller/dist --workpath build/pyinstaller/work installer/hartwell.spec

# Safety check: no settings or .env files may end up in the bundle.
if find build/pyinstaller/dist \( -name ".env" -o -name "settings.json" \) | grep -q .; then
  echo "Secret file found in the build" >&2; exit 1
fi

echo "3/3 Making the .deb package"
PKG="build/deb/hartwell-house_${VERSION}_amd64"
rm -rf "$PKG"
mkdir -p "$PKG/DEBIAN" "$PKG/opt/hartwell-house" "$PKG/usr/bin" "$PKG/usr/share/applications" \
         "$PKG/usr/share/icons/hicolor/256x256/apps"
cp -a build/pyinstaller/dist/HartwellHouse/. "$PKG/opt/hartwell-house/"
ln -s /opt/hartwell-house/HartwellHouse "$PKG/usr/bin/hartwell-house"
cp installer/linux/hartwell-house.desktop "$PKG/usr/share/applications/hartwell-house.desktop"
cp installer/assets/icon-256.png "$PKG/usr/share/icons/hicolor/256x256/apps/hartwell-house.png"
sed "s/@VERSION@/${VERSION}/" installer/linux/control > "$PKG/DEBIAN/control"
echo "Installed-Size: $(du -sk "$PKG" | cut -f1)" >> "$PKG/DEBIAN/control"
chmod -R u+rwX,go+rX,go-w "$PKG"
mkdir -p dist
dpkg-deb --build --root-owner-group "$PKG" "dist/HartwellHouse-${VERSION}.deb"
echo "Done: dist/HartwellHouse-${VERSION}.deb"
