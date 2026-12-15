#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
# Führt einen Prüfer gegen die Testdaten aus: bash pruefen.sh BEFEHL [ARGUMENTE...]
set -u
HIER="$(cd "$(dirname "$0")" && pwd)"
BEFEHL=("$@")
fehler=0

pruefe() {  # Datei, erwartete Ausgabe, erwarteter Exit-Code
  local ausgabe code
  ausgabe="$("${BEFEHL[@]}" "$HIER/testdaten/$1" 2>&1)"; code=$?
  if [ "$ausgabe" = "$2" ] && [ "$code" = "$3" ]; then
    echo "ok     $1"
  else
    echo "FEHLER $1: erwartet '$2' ($3), erhalten '$ausgabe' ($code)"
    fehler=1
  fi
}

pruefe gut.tsv "intakt 3" 0
pruefe manipuliert.tsv "unterbrochen 2" 1
pruefe kaputt.tsv "ungueltig 2" 2
exit $fehler
