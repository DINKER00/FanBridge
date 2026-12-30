#!/usr/bin/env bash
set -Eeuo pipefail

REPO_OWNER="DINKER00"
REPO_NAME="FanBridge"
REPO_BRANCH="main"
APT_BASE_URL="https://dinker00.github.io/${REPO_NAME}"
ARCHIVE_URL="https://codeload.github.com/${REPO_OWNER}/${REPO_NAME}/zip/refs/heads/${REPO_BRANCH}"

if [[ ${EUID} -ne 0 ]]; then
  echo "Please run this installer with sudo." >&2
  exit 1
fi
if [[ ! -r /dev/tty ]]; then
  echo "This installer needs an interactive terminal." >&2
  exit 1
fi
command -v curl >/dev/null 2>&1 || { echo "curl is required. Install curl and rerun." >&2; exit 1; }
command -v dpkg-deb >/dev/null 2>&1 || { echo "dpkg-deb is required (provided by dpkg)." >&2; exit 1; }

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
ARCHIVE="$TMP_DIR/fanbridge.zip"
echo "Downloading FanBridge source..."
curl -fsSL --retry 3 "$ARCHIVE_URL" -o "$ARCHIVE"
python3 - "$ARCHIVE" "$TMP_DIR/source" <<'PYZIP'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as archive:
    archive.extractall(sys.argv[2])
PYZIP
SOURCE_DIR="$TMP_DIR/source/${REPO_NAME}-${REPO_BRANCH}"
[[ -f "$SOURCE_DIR/packaging/build-deb.sh" ]] || { echo "The downloaded repository is missing packaging/build-deb.sh." >&2; exit 1; }

REQUIRED_PACKAGES=(python3 python3-serial systemd)
MISSING_PACKAGES=()
for package in "${REQUIRED_PACKAGES[@]}"; do
  if ! dpkg-query -W -f='${Status}' "$package" 2>/dev/null | grep -q 'install ok installed'; then
    MISSING_PACKAGES+=("$package")
  fi
done
if ((${#MISSING_PACKAGES[@]})); then
  echo "FanBridge requires: ${MISSING_PACKAGES[*]}"
  printf 'Install the missing APT dependencies now? [Y/n] ' > /dev/tty
  IFS= read -r answer < /dev/tty || answer=""
  case "$answer" in
    ""|[Yy]|[Yy][Ee][Ss]) apt-get update; apt-get install -y "${MISSING_PACKAGES[@]}" ;;
    [Nn]|[Nn][Oo]) echo "Installation cancelled. FanBridge requires these dependencies." >&2; exit 1 ;;
    *) echo "Please answer Y or N. Installation cancelled." >&2; exit 1 ;;
  esac
fi

mkdir -p "$TMP_DIR/debs"
bash "$SOURCE_DIR/packaging/build-deb.sh" --output "$TMP_DIR/debs"
DEB_FILE="$(find "$TMP_DIR/debs" -maxdepth 1 -name 'fanbridge_*.deb' -print -quit)"
[[ -n "$DEB_FILE" ]] || { echo "The FanBridge Debian package was not produced." >&2; exit 1; }
echo "Installing FanBridge as a Debian package..."
apt-get install -y "$DEB_FILE"

# Register the signed repository only after its published metadata and key are reachable.
KEY_URL="$APT_BASE_URL/fanbridge-archive-keyring.gpg"
INRELEASE_URL="$APT_BASE_URL/dists/stable/InRelease"
if curl -fsSL "$KEY_URL" -o "$TMP_DIR/fanbridge-archive-keyring.gpg" \
   && curl -fsSI "$INRELEASE_URL" >/dev/null 2>&1; then
  install -D -m 0644 "$TMP_DIR/fanbridge-archive-keyring.gpg" /usr/share/keyrings/fanbridge-archive-keyring.gpg
  printf 'deb [signed-by=/usr/share/keyrings/fanbridge-archive-keyring.gpg] %s stable main\n' "$APT_BASE_URL" \
    > /etc/apt/sources.list.d/fanbridge.list
  if apt-get update; then
    echo "Signed FanBridge APT repository registered. Future updates arrive through sudo apt upgrade."
  else
    rm -f /etc/apt/sources.list.d/fanbridge.list /usr/share/keyrings/fanbridge-archive-keyring.gpg
    echo "FanBridge installed, but APT repository validation failed. The repository source and key were not kept." >&2
  fi
else
  echo "FanBridge is installed, but its signed APT repository is not published yet."
  echo "After the repository is published, rerun this installer once to register it for apt upgrades."
fi

echo
echo "FanBridge package installation complete."
echo "Configure it with: sudo fanbridge setup"
echo "Start it with: sudo systemctl start fanbridge.service"
