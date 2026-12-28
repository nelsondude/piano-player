#!/bin/zsh
# Keeps adder.py, behind the website's "Add songs", running on this Mac:  zsh transcribe/service.sh install | remove
# Only devices on the Tailscale network can reach it, at https://<this Mac>.<network>.ts.net:8443.
set -e
cd ${0:h}/..; name=local.piano-player-adder; plist=~/Library/LaunchAgents/$name.plist
launchctl bootout gui/$UID/$name 2>/dev/null || true
if [[ $1 == install ]]; then
  mkdir -p .local/transcribe
  cat > $plist <<END
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$name</string>
  <key>ProgramArguments</key><array>
    <string>$(whence -p uv)</string><string>run</string><string>--no-sync</string><string>python</string><string>transcribe/adder.py</string>
  </array>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string></dict>
  <key>WorkingDirectory</key><string>$PWD</string>
  <key>RunAtLoad</key><true/><key>KeepAlive</key><true/><key>ThrottleInterval</key><integer>30</integer>
  <key>StandardOutPath</key><string>$PWD/.local/transcribe/adder.log</string>
  <key>StandardErrorPath</key><string>$PWD/.local/transcribe/adder.log</string>
</dict></plist>
END
  for try in 1 2 3 4 5; do launchctl bootstrap gui/$UID $plist 2>/dev/null && break; sleep 1; done
  tailscale serve --bg --https=8443 http://127.0.0.1:4180 > /dev/null
  launchctl print gui/$UID/$name > /dev/null && echo "Running."
elif [[ $1 == remove ]]; then
  rm -f $plist
  tailscale serve --https=8443 off 2>/dev/null || true
  echo "Removed."
else
  echo "install or remove?"; exit 1
fi
