# Mitmachen

Danke für deine Hilfe. Am wertvollsten sind **Broker mit Quelle**.

## Broker hinzufügen

Eine Zeile in `daten/broker_dach.csv`:

    name,email,region,sprache,quelle
    Beispiel GmbH,datenschutz@example.com,eu,de,https://example.com/datenschutz

Regeln:

- `quelle` ist Pflicht und muss ein Link sein, auf dem die Adresse wirklich steht.
- Keine Adressen aus dem Gedächtnis, keine geratenen Adressen.
- Prüfen mit `python3 schlussstrich.py import daten/broker_dach.csv --streng`.

## Code

    python3 -m unittest discover -s tests -v

Die Tests laufen bei jedem Push auf Linux, Windows und macOS. Ein Test prüft, dass keine privaten E-Mail-Adressen oder Telefonnummern im Repository landen.
