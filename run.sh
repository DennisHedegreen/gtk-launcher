#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Auto-detect nvm node path if available
NVM_BIN=""
if [ -d "$HOME/.nvm/versions/node" ]; then
    NVM_BIN=$(ls -d "$HOME/.nvm/versions/node"/*/bin 2>/dev/null | sort -V | tail -1)
fi

exec env -i \
  HOME="$HOME" \
  USER="$USER" \
  LOGNAME="$LOGNAME" \
  SHELL="/bin/bash" \
  PATH="${NVM_BIN:+$NVM_BIN:}$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin" \
  DISPLAY="${DISPLAY:-:0}" \
  XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}" \
  XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-}" \
  DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-}" \
  WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-}" \
  /usr/bin/python3 "$SCRIPT_DIR/launcher.py"
