#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT="$ROOT/dist"
if [[ "${1:-}" == "--output" ]]; then OUTPUT="${2:?missing output directory}"; fi
VERSION="$(sed -n 's/^__version__ = "\([^"]*\)"$/\1/p' "$ROOT/src/fanbridge/__init__.py")"
PROJECT_VERSION="$(sed -n 's/^version = "\([^"]*\)"$/\1/p' "$ROOT/pyproject.toml")"
[[ -n "$VERSION" && "$VERSION" == "$PROJECT_VERSION" ]] || {
  echo 'FanBridge version mismatch between src/fanbridge/__init__.py and pyproject.toml.' >&2
  exit 1
}
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$OUTPUT" \
  "$STAGE/DEBIAN" \
  "$STAGE/usr/lib/python3/dist-packages/fanbridge" \
  "$STAGE/usr/bin" \
  "$STAGE/lib/systemd/system" \
  "$STAGE/etc/fanbridge"
cp -a "$ROOT/src/fanbridge/." "$STAGE/usr/lib/python3/dist-packages/fanbridge/"
find "$STAGE/usr/lib/python3/dist-packages/fanbridge" -type d -name __pycache__ -prune -exec rm -rf {} +
install -m 0755 "$ROOT/debian/fanbridge-cli" "$STAGE/usr/bin/fanbridge"
install -m 0644 "$ROOT/debian/fanbridge.service" "$STAGE/lib/systemd/system/fanbridge.service"
install -m 0640 "$ROOT/config/default.json" "$STAGE/etc/fanbridge/config.json"
cat > "$STAGE/DEBIAN/control" <<CONTROL
Package: fanbridge
Version: $VERSION
Section: admin
Priority: optional
Architecture: all
Maintainer: DINKER00 <DINKER00@users.noreply.github.com>
Description: USB serial PWM fan controller for Linux
 FanBridge controls a PWM fan hub through a supported USB serial microcontroller.
Depends: python3 (>= 3.8), python3-serial (>= 3.4), systemd
CONTROL
cat > "$STAGE/DEBIAN/conffiles" <<'CONFFILES'
/etc/fanbridge/config.json
CONFFILES
install -m 0755 "$ROOT/debian/postinst" "$STAGE/DEBIAN/postinst"
install -m 0755 "$ROOT/debian/prerm" "$STAGE/DEBIAN/prerm"
install -m 0755 "$ROOT/debian/postrm" "$STAGE/DEBIAN/postrm"
dpkg-deb --build --root-owner-group "$STAGE" "$OUTPUT/fanbridge_${VERSION}_all.deb"
echo "Built $OUTPUT/fanbridge_${VERSION}_all.deb"
