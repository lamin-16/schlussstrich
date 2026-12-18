# Referenz-Prüfer

Kleine, unabhängige Programme, die die Hash-Kette des Protokolls prüfen. Sie sind unabhängig vom Hauptprogramm: Wer seine Beweise kontrollieren will, muss nicht dem Programm vertrauen, das sie geschrieben hat.

## Datei erzeugen

    python3 schlussstrich.py kettenexport kette.tsv

## Format

UTF-8, Zeilen mit LF. Pro Zeile sechs Felder, getrennt durch Tabulatoren:

    broker  art  am  frist  inhalt_hash  kette

## Vorschrift

Für jede Zeile `i` (Zählung ab 1), mit `prev` = `kette` der Vorzeile (bei der ersten Zeile der leere Text):

1. `roh = prev + "|" + broker + "|" + art + "|" + am + "|" + frist + "|" + inhalt_hash`
2. `erwartet = SHA-256(roh als UTF-8)` als kleingeschriebener Hex-Text
3. Ist `erwartet` ungleich `kette`, Ausgabe `unterbrochen i` und Exit-Code 1.

Zeilen ohne sechs Felder: Ausgabe `ungueltig i` und Exit-Code 2, wobei `i` die Nummer der fehlerhaften Zeile unter den bisher gelesenen Zeilen ist. Leere Zeilen werden übersprungen.
Am Ende: Ausgabe `intakt N` und Exit-Code 0.

## Testen

    bash referenz/pruefen.sh BEFEHL

Zum Beispiel `bash referenz/pruefen.sh python3 referenz/python/pruefkette.py`. Das Skript führt den Prüfer gegen `testdaten/` aus. Die Testdaten erzeugt `erzeuge_testdaten.py` aus der Formel des Hauptprogramms; ein Test stellt sicher, dass beides übereinstimmt.

## Übersetzen

| Sprache | Befehl | Hinweis |
|---|---|---|
| Python | `python3 referenz/python/pruefkette.py DATEI` | |
| Go | `go build -o referenz/go/pruefkette referenz/go/pruefkette.go` | |
| Zig | `zig build-exe referenz/zig/pruefkette.zig -O ReleaseSafe -femit-bin=referenz/zig/pruefkette` | CI nutzt Zig 0.13.0, die Schnittstelle ändert sich zwischen Versionen |
| D | `ldc2 referenz/d/pruefkette.d -of=referenz/d/pruefkette` | |
| Crystal | `crystal build referenz/crystal/pruefkette.cr -o referenz/crystal/pruefkette` | |
| V | `v -o referenz/v/pruefkette referenz/v/pruefkette.v` | |
| Ada | `cd referenz/ada && gnatmake pruefkette.adb` | nutzt `GNAT.SHA256`, also nur mit GNAT |
| Nim | `nim c -d:release -o:referenz/nim/pruefkette referenz/nim/pruefkette.nim` | eigenes SHA-256, da die Standardbibliothek keines enthält |
| OCaml | `ocamlopt -o referenz/ocaml/pruefkette referenz/ocaml/pruefkette.ml` | eigenes SHA-256 |
| Haskell | `ghc -O0 -o referenz/haskell/pruefkette referenz/haskell/Pruefkette.hs` | eigenes SHA-256 |
| Chapel | `chpl referenz/chapel/pruefkette.chpl -o referenz/chapel/pruefkette` | eigenes SHA-256; CI nutzt das Docker-Image `chapel/chapel` |

Welche Prüfer aktuell fehlerfrei übersetzen und die Testdaten bestehen, zeigt der Workflow „Referenz-Prüfer“ im Reiter Actions.
