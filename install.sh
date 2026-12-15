#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
# Schlussstrich installieren. Optional: --cron richtet einen wöchentlichen Lauf ein.
set -euo pipefail

ZIEL="${HOME}/.local/bin"
DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$ZIEL" "${HOME}/.schlussstrich"
chmod 700 "${HOME}/.schlussstrich"

if command -v python3 >/dev/null 2>&1; then
  install -m 755 "$DIR/schlussstrich.py" "$ZIEL/schlussstrich"
  echo "Python-Version installiert: $ZIEL/schlussstrich"
else
  echo "Python 3 fehlt. Installiere es oder baue die Go-Version: cd go && go build -o schlussstrich" >&2
  exit 1
fi

if [[ "${1:-}" == "--cron" ]]; then
  ENV="${HOME}/.schlussstrich/env"
  if [[ ! -f "$ENV" ]]; then
    echo "export SCHLUSSSTRICH_SMTP_PASS='HIER-APP-PASSWORT'" > "$ENV"
    chmod 600 "$ENV"
    echo "Bitte App-Passwort eintragen in: $ENV"
  fi
  ZEILE="0 9 * * 1 . $ENV && $ZIEL/schlussstrich senden --echt --limit 20"
  ( crontab -l 2>/dev/null | grep -v 'schlussstrich senden' ; echo "$ZEILE" ) | crontab -
  echo "Cron eingerichtet (montags 09:00, 20 Anfragen pro Lauf)."
fi

echo "Nächster Schritt: schlussstrich init"
