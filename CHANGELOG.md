# Änderungen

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
