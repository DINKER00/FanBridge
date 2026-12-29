#!/usr/bin/env bash
set -euo pipefail
if [[ ${EUID} -ne 0 ]]; then echo 'Run with sudo.' >&2; exit 1; fi
ROOT="$(cd "$(dirname "$0")" && pwd)"
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y python3 python3-serial lm-sensors
install -d /opt/fanbridge /etc/fanbridge
cp -a "$ROOT/src/fanbridge" /opt/fanbridge/
if [[ ! -f /etc/fanbridge/config.json ]]; then cp "$ROOT/config/default.json" /etc/fanbridge/config.json; fi
cat >/usr/local/bin/fanbridge <<'WRAP'
#!/usr/bin/env bash
export PYTHONPATH=/opt/fanbridge${PYTHONPATH:+:$PYTHONPATH}
exec /usr/bin/python3 -m fanbridge.cli "$@"
WRAP
chmod 755 /usr/local/bin/fanbridge
cat >/etc/systemd/system/fanbridge.service <<'UNIT'
[Unit]
Description=FanBridge PWM fan controller
After=multi-user.target
[Service]
Type=simple
Environment=PYTHONPATH=/opt/fanbridge
ExecStart=/usr/bin/python3 -m fanbridge.daemon
Restart=always
RestartSec=3
User=root
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable fanbridge.service
printf '\nFanBridge files installed. Run: sudo fanbridge setup\nThen: sudo systemctl start fanbridge.service\n'
