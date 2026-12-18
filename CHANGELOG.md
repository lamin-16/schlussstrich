# Änderungen

## 0.4.1

- Vier weitere unabhängige Prüfer in `referenz/`: Nim, OCaml, Haskell, Chapel (mit eigenem SHA-256, da deren Standardbibliothek keines enthält)

## 0.4.0

- Neuer Befehl `kettenexport`: schreibt die Hash-Kette als Textdatei
- Ordner `referenz/` mit unabhängigen Prüfern für diese Datei (Python, Go, Zig, D, Crystal, V, Ada), gemeinsamer Vorschrift und Testdaten
- Eigener Workflow „Referenz-Prüfer“, der jeden Prüfer übersetzt und gegen die Testdaten laufen lässt

## 0.3.1

- Sicherheit: Beim echten Senden (`senden --echt`, `auskunft --echt`) werden ohne `--limit` höchstens 20 Briefe pro Lauf gesendet. Frühere Versionen sendeten ohne Limit an alle offenen Broker
- `.gitignore` schützt lokale Dateien mit persönlichen Daten (Beschwerdeentwürfe, Verlaufsdatenbank, Profil)

## 0.3.0

- Lizenzwechsel von MIT zu Apache-2.0 (mit NOTICE-Datei). Bereits veröffentlichte Versionen 0.1.0 und 0.2.0 blieben unter MIT, wer sie erhalten hat, darf sie weiter so nutzen
- Installation mit `pip install .` (pyproject.toml)
- SECURITY.md, Pull-Request-Vorlage, Dependabot für GitHub Actions
- Tests für Lizenz und Paketdaten

## 0.2.0

- Quellenpflicht für Broker (Spalte `quelle`, `import --streng`, `pruefen`); echtes Senden nur an Broker mit Quelle
- Auskunftsersuchen nach Art. 15 DSGVO (`auskunft`)
- Import der CSV des kalifornischen Broker-Registers (`register`)
- Beweissicherung: Hash-Kette (`pruefkette`) und Beschwerdeentwurf nach Art. 77 DSGVO (`beschwerde`)
- Farbiges Terminal-Banner und README-Banner
- Tests (35) und Continuous Integration auf Linux, Windows und macOS
- Lizenzkopf (SPDX) in allen Quelldateien
- Go-Version: Quellenpflicht beim echten Senden; sie kennt weiterhin nur `import`, `vorschau`, `senden`, `export`, `status`

## 0.1.0

- Erste Version: Löschungsbriefe auf Deutsch und Englisch, Fristen, Senden, HTML-Export, Erinnerungen, Postfachprüfung
