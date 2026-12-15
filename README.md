<p align="center">
  <img src="assets/banner.svg" alt="Schlussstrich" width="100%">
</p>

<p align="center">
  <img src="assets/logo.png" alt="Schlussstrich" width="260">
</p>

<h1 align="center">Schlussstrich</h1>

<p align="center">
  <b>Zieh einen Schlussstrich unter Datenhändler.</b><br>
  Löschanfragen an Datenbroker: lokal, ohne Abhängigkeiten, mit Fristenkontrolle.
</p>

<p align="center">
  <img alt="Lizenz Apache-2.0" src="https://img.shields.io/badge/Lizenz-Apache--2.0-C9A227?style=flat-square">
  <img alt="Python 3.9+" src="https://img.shields.io/badge/Python-3.9%2B-C9A227?style=flat-square">
  <img alt="Go 1.21+" src="https://img.shields.io/badge/Go-1.21%2B-C9A227?style=flat-square">
  <img alt="Keine Abhängigkeiten" src="https://img.shields.io/badge/Abh%C3%A4ngigkeiten-keine-C9A227?style=flat-square">
  <a href="https://github.com/lamin-16/schlussstrich/actions"><img alt="Tests" src="https://github.com/lamin-16/schlussstrich/actions/workflows/tests.yml/badge.svg"></a>
</p>

<p align="center">
  <a href="#schnellstart">Schnellstart</a> ·
  <a href="#befehle">Befehle</a> ·
  <a href="#rechtsgrundlagen">Rechtsgrundlagen</a> ·
  <a href="#grenzen">Grenzen</a> ·
  <a href="#english">English</a>
</p>

---

## Worum es geht

Datenbroker sammeln Namen, Adressen und Gewohnheiten und verkaufen sie weiter. Du hast das Recht, die Löschung zu verlangen. Das Problem ist der Aufwand: Hunderte Firmen, jede mit eigener Adresse, eigener Frist und eigenen Ausreden.

Schlussstrich nimmt dir die Routine ab:

- schreibt das Löschungsverlangen mit der richtigen Rechtsgrundlage, auf **Deutsch oder Englisch**
- verschickt es über **dein eigenes Postfach** oder gibt es dir fertig zum Absenden
- merkt sich **Fristen** in einer lokalen Datenbank
- **erinnert** Broker, die schweigen
- erkennt Antworten im Postfach

Alles läuft auf deinem Rechner. Es gibt kein Konto, keinen Server und keine Cloud.

## Ablauf

```mermaid
flowchart LR
  A[init<br>Profil anlegen] --> B[import<br>Broker-Liste]
  B --> C[vorschau<br>Brief prüfen]
  C --> D[senden oder export]
  D --> E{Frist<br>abgelaufen?}
  E -- ja --> F[nachfassen]
  E -- nein --> G[antworten<br>Postfach prüfen]
```

## Schnellstart

```bash
git clone https://github.com/lamin-16/schlussstrich
cd schlussstrich
./install.sh
schlussstrich init
schlussstrich import brokers.beispiel.csv
schlussstrich vorschau
schlussstrich senden          # Probelauf, es wird nichts verschickt
```

Echt senden braucht ein App-Passwort deines Mailanbieters:

```bash
export SCHLUSSSTRICH_SMTP_PASS='dein-app-passwort'
schlussstrich senden --echt --limit 20
```

Ohne SMTP-Zugang: `schlussstrich export` erzeugt eine HTML-Seite mit einem Link pro Broker. Ein Tipp öffnet dein Mailprogramm mit fertigem Brief.

Go statt Python:

```bash
cd go && go build -o schlussstrich .
```

## Befehle

| Befehl | Wirkung |
|---|---|
| `init` | Profil anlegen (bleibt lokal, Rechte 600) |
| `import DATEI` | Broker aus CSV oder JSON laden |
| `vorschau` | ersten offenen Brief anzeigen |
| `senden` | Probelauf; mit `--echt` wird gesendet, `--limit N` begrenzt |
| `export` | HTML-Seite mit mailto-Links erzeugen |
| `status` | Überblick: gesendet, beantwortet, überfällig |
| `pruefen` | Broker ohne Quellenangabe auflisten (`import --streng` überspringt sie) |
| `auskunft` | Auskunftsersuchen nach Art. 15 DSGVO (nur Region eu, Probelauf ohne `--echt`) |
| `register DATEI` | Importiert die CSV des kalifornischen Broker-Registers (Region us-ca, Quelle: offizielles Register) |
| `pruefkette` | Prüft per Hash-Kette, ob der Verlauf unverändert ist |
| `kettenexport DATEI` | Schreibt die Hash-Kette als Textdatei für die unabhängigen Prüfer in `referenz/` |
| `beschwerde BROKER` | Entwurf einer Beschwerde nach Art. 77 DSGVO aus dem Protokoll (nur Region eu) |
| `nachfassen` | Erinnerung an Broker mit abgelaufener Frist |
| `antworten --imap HOST` | Postfach prüfen und Antworten markieren |

Die Go-Version kennt `import`, `vorschau`, `senden`, `export` und `status`.

## Rechtsgrundlagen

| Region | Gesetz | Frist |
|---|---|---|
| `eu` | DSGVO, Art. 17 und Art. 21 | 30 Tage |
| `us-ca` | CCPA/CPRA, Cal. Civ. Code §1798.105 | 45 Tage |
| `br` | LGPD, Art. 18 | 15 Tage |
| `ca` | PIPEDA, Principle 4.3.8 | 30 Tage |

Broker-Liste als CSV: `name,email,region,sprache`.

## Datenschutz

- Alle Daten liegen in `~/.schlussstrich`. Nichts wird hochgeladen.
- Das Passwort wird nie gespeichert, es kommt aus `SCHLUSSSTRICH_SMTP_PASS`.
- Die Briefe enthalten nur, was du im Profil einträgst. Telefon, Adresse und Geburtsjahr sind freiwillig.
- Ausweisdokumente werden nie gesendet.
- Probelauf ist Standard. Echt gesendet wird nur mit `--echt`.
- Ohne `--limit` werden pro Lauf höchstens 20 Briefe gesendet.

## Grenzen

Ehrlich gesagt, was dieses Projekt noch nicht kann:

- **Das Repository enthält nur Beispiel-Broker.** Echte Adressen musst du selbst aus offiziellen Registern eintragen, etwa dem Register der kalifornischen Datenschutzbehörde.
- Es gibt noch keine automatische Aktualisierung der Broker-Liste. Echtes Senden geht nur an Broker mit Quellenangabe (Spalte `quelle`).
- Es gibt keine automatische Auswertung von Antworten wie "bitte Ausweis senden". Das erkennst du selbst.
- Du bist für die Briefe verantwortlich, die du verschickst. Lies sie vorher.
- Schlussstrich ist keine Rechtsberatung.

## Roadmap

- [ ] Broker-Liste für Deutschland, Österreich und die Schweiz, mit zuständiger Aufsichtsbehörde je Bundesland
- [x] Auskunftsersuchen nach Art. 15 DSGVO vor der Löschung
- [ ] Automatischer Abruf offizieller Broker-Register
- [x] Tests und Continuous Integration
- [ ] Weitere Länder

## Mitmachen

Hilfreich sind vor allem:

1. **Broker aus öffentlichen Registern**, mit Link zur Quelle
2. **Gesetzestexte weiterer Länder**, mit Link zum Originaltext
3. Fehlerberichte und Verbesserungen der Briefe

Bitte keine Adressen ohne Quelle.

## English

Schlussstrich sends legal deletion and opt-out requests to data brokers from your own mailbox, tracks statutory deadlines in a local SQLite database, and chases brokers that stay silent. One Python file with no dependencies, plus a Go port. Letters in German and English. Everything stays on your machine.

The repository ships **example brokers only**. Add real broker addresses from official registries yourself. It is not legal advice.

## Unabhängige Prüfer

`schlussstrich kettenexport kette.tsv` schreibt die Hash-Kette deines Protokolls in eine Textdatei. Im Ordner `referenz/` liegen kleine, unabhängige Programme in mehreren Sprachen, die diese Datei prüfen. So musst du nicht dem Hauptprogramm vertrauen, wenn du deine Beweise kontrollierst. Alle folgen derselben Vorschrift (`referenz/README.md`) und laufen gegen dieselben Testdaten. Welche Prüfer gerade fehlerfrei übersetzen und bestehen, zeigt der Workflow „Referenz-Prüfer“ im Reiter Actions.

## Installation mit pip

Aus einem Klon des Repositories:

    pip install .
    schlussstrich --version

Es ist noch nichts auf PyPI veröffentlicht.

## Lizenz

Apache License 2.0, siehe [LICENSE](LICENSE) und [NOTICE](NOTICE).

## Daten

- `daten/broker_dach.csv`: Broker aus Deutschland, Österreich und der Schweiz. Jede Zeile braucht eine Quelle (Link). Noch leer, Beiträge willkommen.
- `daten/aufsichtsbehoerden.csv`: Aufsichtsbehörden. Für Unternehmen sind meist die Landesbehörden zuständig, nicht der Bund. In Bayern gibt es für Unternehmen eine andere Behörde als für öffentliche Stellen. Bitte immer auf der offiziellen Behördenliste prüfen.

## Hinweis zu Region us-ca

Die Briefe der Region `us-ca` berufen sich auf kalifornisches Recht (CCPA/CPRA). Nutze sie nur, wenn du in Kalifornien lebst. Kalifornier können außerdem den offiziellen Dienst DROP verwenden. Für andere Länder gilt das jeweilige Recht, siehe Tabelle oben.

## Beweissicherung

Jeder gesendete Brief wird mit einer SHA-256-Prüfsumme ins Protokoll geschrieben, und jeder Eintrag ist mit dem vorherigen verkettet. `pruefkette` zeigt, ob etwas nachträglich geändert oder gelöscht wurde. `beschwerde BROKER` erzeugt aus dem Protokoll den Entwurf einer Beschwerde bei der Aufsichtsbehörde.

Grenzen: Die Kette entdeckt Veränderungen, ist aber kein gerichtsfester Beweis. Wer die Datenbank besitzt, kann die Kette neu berechnen. Schick dir den letzten Hash per E-Mail, dann verankert der Zeitstempel deines Anbieters den Stand. Der Beschwerdeentwurf ersetzt keine Rechtsberatung.
