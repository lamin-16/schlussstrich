#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
"""Schlussstrich - Löschanfragen an Datenbroker, lokal und ohne Abhängigkeiten.

Alles bleibt auf deinem Rechner: Profil, Broker-Liste, Verlauf (SQLite).
Befehle: init | import | vorschau | senden | status | nachfassen | export | antworten
"""
import argparse, csv, hashlib, html, json, os, smtplib, sqlite3, ssl, sys, time, imaplib, email
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import quote

__version__ = "0.4.1"
LIMIT_ECHT = 20  # Obergrenze pro Lauf beim echten Senden, wenn kein --limit angegeben ist
HOME = Path(os.environ.get("SCHLUSSSTRICH_HOME", Path.home() / ".schlussstrich"))
PROFIL, DB = HOME / "profil.json", HOME / "verlauf.db"

# Farben (ANSI). Aus bei NO_COLOR oder wenn die Ausgabe kein Terminal ist.
GOLD, FETT, DIM = "\033[38;5;178m", "\033[1m", "\033[2m"
GRUEN, ROT, RESET = "\033[32m", "\033[31m", "\033[0m"

def farbe(text, code):
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return str(text)
    return f"{code}{text}{RESET}"

def banner():
    linie = farbe("━" * 30, GOLD)
    print(linie)
    print(farbe("SCHLUSSSTRICH", GOLD + FETT) + farbe(f"  v{__version__}", DIM))
    print(farbe("Löschanfragen an Datenbroker", DIM))
    print(linie)

# Rechtsgrundlage und gesetzliche Frist (Tage) je Region
RECHT = {
    "eu":  ("DSGVO/GDPR, Art. 17 (Löschung) und Art. 21 (Widerspruch)", 30),
    "us-ca": ("CCPA/CPRA, Cal. Civ. Code §1798.105 und §1798.120", 45),
    "br":  ("LGPD, Art. 18", 15),
    "ca":  ("PIPEDA, Principle 4.3.8", 30),
    "xx":  ("geltende Datenschutzgesetze", 30),
}

TEXT = {
 "de": {
  "betreff": "Löschungsverlangen und Widerspruch gegen Weiterverkauf – {name}",
  "body": ("Sehr geehrte Damen und Herren,\n\n"
    "nach {recht} verlange ich die unverzügliche Löschung aller personenbezogenen "
    "Daten, die {broker} über mich gespeichert hat, und widerspreche jeder weiteren "
    "Verarbeitung, Weitergabe oder dem Verkauf.\n\nMeine Angaben zur Zuordnung:\n{daten}\n"
    "Bitte bestätigen Sie die Löschung schriftlich innerhalb von {frist} Tagen und "
    "informieren Sie alle Empfänger, an die Sie meine Daten weitergegeben haben. "
    "Ausweisdokumente übermittle ich nicht; die obigen Angaben genügen zur Zuordnung.\n\n"
    "Mit freundlichen Grüßen\n{name}\n"),
  "auskunft_betreff": "Auskunftsersuchen nach Art. 15 DSGVO – {name}",
  "auskunft": ("Sehr geehrte Damen und Herren,\n\nnach Art. 15 DSGVO bitte ich um Auskunft, ob {broker} "
    "personenbezogene Daten über mich verarbeitet. Falls ja, bitte ich um eine Kopie dieser Daten sowie um "
    "Auskunft über Verarbeitungszwecke, Datenkategorien, Empfänger, Speicherdauer und die Herkunft der Daten.\n\n"
    "Meine Angaben zur Zuordnung:\n{daten}\nBitte antworten Sie innerhalb eines Monats (Art. 12 Abs. 3 DSGVO). "
    "Ausweisdokumente übermittle ich nicht; die obigen Angaben genügen zur Zuordnung.\n\n"
    "Mit freundlichen Grüßen\n{name}\n"),
  "nachfass_betreff": "ERINNERUNG: Löschungsverlangen vom {datum} – {name}",
  "nachfass": ("Sehr geehrte Damen und Herren,\n\nam {datum} habe ich Sie nach {recht} zur Löschung "
    "meiner Daten aufgefordert. Die Frist von {frist} Tagen ist abgelaufen, eine Bestätigung liegt mir nicht vor. "
    "Ich bitte um Erledigung innerhalb von 7 Tagen und behalte mir eine Beschwerde bei der zuständigen "
    "Aufsichtsbehörde vor.\n\nMit freundlichen Grüßen\n{name}\n"),
 },
 "en": {
  "betreff": "Deletion request and objection to sale of personal data – {name}",
  "body": ("Dear Sir or Madam,\n\nunder {recht}, I request the immediate deletion of all personal "
    "data {broker} holds about me, and I object to any further processing, sharing or sale.\n\n"
    "Details to locate my records:\n{daten}\nPlease confirm deletion in writing within {frist} days "
    "and notify every recipient you passed my data to. I will not provide ID documents; "
    "the details above suffice to identify me.\n\nKind regards\n{name}\n"),
  "auskunft_betreff": "Access request under Art. 15 GDPR – {name}",
  "auskunft": ("Dear Sir or Madam,\n\nunder Art. 15 GDPR, please tell me whether {broker} processes personal "
    "data about me. If so, please send me a copy of that data and information on the purposes, categories, "
    "recipients, storage period and source of the data.\n\nDetails to locate my records:\n{daten}\n"
    "Please reply within one month (Art. 12(3) GDPR). I will not provide ID documents; "
    "the details above suffice to identify me.\n\nKind regards\n{name}\n"),
  "nachfass_betreff": "REMINDER: deletion request of {datum} – {name}",
  "nachfass": ("Dear Sir or Madam,\n\non {datum} I asked you to delete my data under {recht}. "
    "The {frist}-day deadline has passed and I have no confirmation. Please comply within 7 days; "
    "otherwise I will complain to the competent authority.\n\nKind regards\n{name}\n"),
 },
}

def db():
    HOME.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS broker(
        name TEXT PRIMARY KEY, email TEXT NOT NULL, region TEXT DEFAULT 'eu', sprache TEXT DEFAULT 'de')""")
    try:
        c.execute("ALTER TABLE broker ADD COLUMN quelle TEXT")
    except sqlite3.OperationalError:
        pass
    c.execute("""CREATE TABLE IF NOT EXISTS log(
        id INTEGER PRIMARY KEY, broker TEXT, art TEXT, am TEXT, frist TEXT, antwort TEXT)""")
    for spalte in ("inhalt_hash", "kette"):
        try:
            c.execute(f"ALTER TABLE log ADD COLUMN {spalte} TEXT")
        except sqlite3.OperationalError:
            pass
    return c

def _kette(prev, broker, art, am, frist, inhalt):
    roh = "|".join([prev or "", broker, art, am, frist, inhalt])
    return hashlib.sha256(roh.encode("utf-8")).hexdigest()

def protokolliere(c, broker, art, am, frist, betreff, text):
    """Schreibt einen Log-Eintrag und verkettet ihn per SHA-256 mit dem vorherigen."""
    inhalt = hashlib.sha256((betreff + "\n" + text).encode("utf-8")).hexdigest()
    row = c.execute("SELECT kette FROM log WHERE kette IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
    prev = row[0] if row else ""
    c.execute("INSERT INTO log(broker,art,am,frist,inhalt_hash,kette) VALUES(?,?,?,?,?,?)",
              (broker, art, am, frist, inhalt, _kette(prev, broker, art, am, frist, inhalt)))

def lade_profil():
    if not PROFIL.exists():
        sys.exit("Kein Profil. Zuerst: schlussstrich init")
    return json.loads(PROFIL.read_text(encoding="utf-8"))

def brief(p, b, nachfass=False, datum="", auskunft=False):
    sprache = b["sprache"] if b["sprache"] in TEXT else "en"
    t = TEXT[sprache]
    recht, frist = RECHT.get(b["region"], RECHT["xx"])
    daten = "\n".join(f"  - {k}: {v}" for k, v in p["daten"].items() if v)
    f = dict(name=p["name"], broker=b["name"], recht=recht, frist=frist, daten=daten, datum=datum)
    if auskunft:
        return t["auskunft_betreff"].format(**f), t["auskunft"].format(**f), 30
    if nachfass:
        return t["nachfass_betreff"].format(**f), t["nachfass"].format(**f), frist
    return t["betreff"].format(**f), t["body"].format(**f), frist

def cmd_init(a):
    HOME.mkdir(parents=True, exist_ok=True)
    print("Profil anlegen (bleibt lokal, Rechte 600). Leer lassen = überspringen.")
    p = {"name": input("Voller Name: ").strip(), "daten": {}, "smtp": {}}
    p["daten"]["E-Mail"] = input("E-Mail-Adresse: ").strip()
    for k in ("Telefon", "Adresse", "Geburtsjahr"):
        p["daten"][k] = input(f"{k}: ").strip()
    p["smtp"] = {"host": input("SMTP-Server (z. B. smtp.example.org): ").strip(),
                 "port": int(input("SMTP-Port [587]: ") or 587),
                 "user": input("SMTP-Benutzer: ").strip()}
    print("Passwort wird NICHT gespeichert, sondern aus SCHLUSSSTRICH_SMTP_PASS gelesen.")
    PROFIL.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(PROFIL, 0o600)
    print("Gespeichert:", PROFIL)

def cmd_import(a):
    c, n, uebersprungen = db(), 0, 0
    src = Path(a.datei)
    rows = json.loads(src.read_text(encoding="utf-8")) if src.suffix == ".json" \
        else list(csv.DictReader(src.read_text(encoding="utf-8").splitlines()))
    for r in rows:
        mail = (r.get("email") or "").strip()
        if "@" not in mail: continue
        quelle = (r.get("quelle") or "").strip()
        if a.streng and not quelle.startswith("http"):
            uebersprungen += 1; continue
        c.execute("INSERT OR REPLACE INTO broker(name,email,region,sprache,quelle) VALUES(?,?,?,?,?)",
                  (r["name"].strip(), mail, r.get("region", "eu"), r.get("sprache", "de"), quelle))
        n += 1
    c.commit(); print(f"{n} Broker importiert, {uebersprungen} ohne Quelle übersprungen.")

def offen(c, a):
    q = "SELECT name,email,region,sprache,COALESCE(quelle,'') FROM broker WHERE name NOT IN (SELECT broker FROM log WHERE art='erstanfrage')"
    rows = [dict(zip(("name", "email", "region", "sprache", "quelle"), r)) for r in c.execute(q)]
    return rows[: a.limit] if a.limit else rows

def cmd_vorschau(a):
    p, c = lade_profil(), db()
    for b in offen(c, a)[:1]:
        s, t, _ = brief(p, b)
        print(f"An: {b['email']}\nBetreff: {s}\n\n{t}")

def cmd_senden(a):
    p, c = lade_profil(), db()
    if a.echt and a.limit is None:
        a.limit = LIMIT_ECHT
        print(f"Hinweis: ohne --limit werden pro Lauf höchstens {LIMIT_ECHT} Briefe gesendet.")
    todo = offen(c, a)
    print(f"{len(todo)} Anfragen {'(Probelauf)' if not a.echt else ''}")
    srv = None
    if a.echt:
        pw = os.environ.get("SCHLUSSSTRICH_SMTP_PASS") or sys.exit("SCHLUSSSTRICH_SMTP_PASS fehlt")
        s = p["smtp"]
        srv = smtplib.SMTP(s["host"], s["port"]); srv.starttls(context=ssl.create_default_context())
        srv.login(s["user"], pw)
    for b in todo:
        if srv and not b["quelle"].startswith("http"):
            print("übersprungen (keine Quelle):", b["name"]); continue
        subj, body, frist = brief(p, b)
        if srv:
            m = EmailMessage(); m["From"] = p["daten"]["E-Mail"]; m["To"] = b["email"]
            m["Subject"] = subj; m.set_content(body)
            try: srv.send_message(m)
            except Exception as e: print("FEHLER", b["name"], e); continue
            protokolliere(c, b["name"], "erstanfrage", date.today().isoformat(),
                          (date.today() + timedelta(days=frist)).isoformat(), subj, body)
            c.commit(); time.sleep(a.pause)
        print(("gesendet  " if srv else "würde senden ") + b["name"])
    if srv: srv.quit()

def cmd_pruefen(a):
    c = db()
    rows = c.execute("SELECT name,email FROM broker WHERE COALESCE(quelle,'') NOT LIKE 'http%'").fetchall()
    gesamt = c.execute("SELECT COUNT(*) FROM broker").fetchone()[0]
    for n, m in rows: print(f"keine Quelle: {n} <{m}>")
    print(f"{gesamt - len(rows)} von {gesamt} Brokern mit Quelle.")
    sys.exit(1 if rows else 0)

def cmd_auskunft(a):
    """Auskunftsersuchen nach Art. 15 DSGVO (nur Region eu; echtes Senden nur mit Quelle)."""
    p, c = lade_profil(), db()
    q = ("SELECT name,email,region,sprache,COALESCE(quelle,'') FROM broker WHERE region='eu' "
         "AND name NOT IN (SELECT broker FROM log WHERE art='auskunft')")
    todo = [dict(zip(("name", "email", "region", "sprache", "quelle"), r)) for r in c.execute(q)]
    if a.echt and a.limit is None:
        a.limit = LIMIT_ECHT
        print(f"Hinweis: ohne --limit werden pro Lauf höchstens {LIMIT_ECHT} Briefe gesendet.")
    if a.limit: todo = todo[: a.limit]
    print(f"{len(todo)} Auskunftsersuchen {'(Probelauf)' if not a.echt else ''}")
    srv = None
    if a.echt:
        pw = os.environ.get("SCHLUSSSTRICH_SMTP_PASS") or sys.exit("SCHLUSSSTRICH_SMTP_PASS fehlt")
        s = p["smtp"]
        srv = smtplib.SMTP(s["host"], s["port"]); srv.starttls(context=ssl.create_default_context())
        srv.login(s["user"], pw)
    for b in todo:
        if srv and not b["quelle"].startswith("http"):
            print("übersprungen (keine Quelle):", b["name"]); continue
        subj, body, frist = brief(p, b, auskunft=True)
        if srv:
            m = EmailMessage(); m["From"] = p["daten"]["E-Mail"]; m["To"] = b["email"]
            m["Subject"] = subj; m.set_content(body)
            try: srv.send_message(m)
            except Exception as e: print("FEHLER", b["name"], e); continue
            protokolliere(c, b["name"], "auskunft", date.today().isoformat(),
                          (date.today() + timedelta(days=frist)).isoformat(), subj, body)
            c.commit(); time.sleep(a.pause)
        print(("gesendet  " if srv else "würde senden ") + b["name"])
    if srv: srv.quit()

def cmd_register(a):
    """Importiert die heruntergeladene CSV des kalifornischen Broker-Registers (Download-Knopf auf der Seite)."""
    import re
    mailre = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
    c, n = db(), 0
    with open(a.datei, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        felder = rd.fieldnames or []
        def finde(wunsch, stichworte):
            if wunsch: return wunsch
            for sw in stichworte:
                for k in felder:
                    if sw in k.lower(): return k
        sp_name = finde(a.spalte_name, ["data broker name", "business name", "name"])
        sp_mail = finde(a.spalte_email, ["request", "privacy", "email"])
        if sp_name not in felder or sp_mail not in felder:
            print("Spalten nicht erkannt. Vorhanden:")
            for k in felder: print(" -", k)
            sys.exit("Bitte --spalte-name und --spalte-email angeben.")
        print(f"Spalte Name: {sp_name} | Spalte E-Mail: {sp_mail}")
        for r in rd:
            name = (r.get(sp_name) or "").strip()
            m = mailre.search((r.get(sp_mail) or "").replace(" [at] ", "@").replace("[at]", "@"))
            if not name or not m: continue
            cur = c.execute("INSERT OR IGNORE INTO broker(name,email,region,sprache,quelle) VALUES(?,?,?,?,?)",
                            (name, m.group(0), "us-ca", "en", a.quelle))
            n += cur.rowcount
            if n <= 3 and cur.rowcount: print(f"  Beispiel: {name} <{m.group(0)}>")
    c.commit(); print(f"{n} Broker aus dem Register importiert (Region us-ca, Quelle: {a.quelle}).")

def cmd_pruefkette(a):
    """Prüft, ob der Verlauf seit dem Schreiben unverändert ist (Hash-Kette)."""
    c = db(); prev = ""; n = 0
    for id_, broker, art, am, frist, inhalt, kette in c.execute(
            "SELECT id,broker,art,am,frist,inhalt_hash,kette FROM log WHERE kette IS NOT NULL ORDER BY id"):
        if _kette(prev, broker, art, am, frist, inhalt) != kette:
            sys.exit(f"Kette unterbrochen bei Eintrag {id_} ({broker}, {art}): der Verlauf wurde verändert.")
        prev = kette; n += 1
    print(f"Kette intakt: {n} Einträge. Letzter Hash: {prev or '-'}")
    if prev: print("Tipp: Schick dir diesen Hash per E-Mail. Der Zeitstempel deines Anbieters verankert den Stand.")

ARTEN = {"erstanfrage": "Löschungsverlangen (Art. 17 DSGVO)", "auskunft": "Auskunftsersuchen (Art. 15 DSGVO)",
         "nachfassen": "Erinnerung"}

def cmd_beschwerde(a):
    """Entwurf einer Beschwerde nach Art. 77 DSGVO aus dem eigenen Protokoll (nur Region eu)."""
    import re
    p, c = lade_profil(), db()
    b = c.execute("SELECT email,region FROM broker WHERE name=?", (a.broker,)).fetchone()
    rows = c.execute("SELECT art,am,frist,inhalt_hash,antwort FROM log WHERE broker=? ORDER BY id", (a.broker,)).fetchall()
    if not b or not rows: sys.exit("Keine Einträge für diesen Broker.")
    if b[1] != "eu": sys.exit("Der Entwurf gilt nur für Broker der Region eu (DSGVO).")
    letzter = c.execute("SELECT kette FROM log WHERE broker=? AND kette IS NOT NULL ORDER BY id DESC LIMIT 1", (a.broker,)).fetchone()
    tab = "\n".join(f"| {am} | {ARTEN.get(art, art)} | {frist} | `{(h or '-')[:16]}` |" for art, am, frist, h, _ in rows)
    antworten = [r[4] for r in rows if r[4]]
    antwort = (f"Eine Antwort ging am {antworten[0]} ein." if antworten
               else "Eine Antwort oder Bestätigung liegt mir bis heute nicht vor.")
    heute = date.today().isoformat()
    text = f"""# Beschwerde nach Art. 77 DSGVO (Entwurf)

An: [zuständige Aufsichtsbehörde eintragen]

Beschwerdeführer: {p["name"]}
Beschwerdegegner: {a.broker} ({b[0]})
Datum: {heute}

## Sachverhalt

Ich habe {a.broker} schriftlich per E-Mail aufgefordert, meine personenbezogenen Daten zu bearbeiten
(siehe Verlauf). Die Frist von einem Monat nach Art. 12 Abs. 3 DSGVO ist abgelaufen.
{antwort}

## Verlauf aus meinem Protokoll

| Datum | Vorgang | Frist | Prüfsumme des Schreibens (SHA-256, gekürzt) |
|---|---|---|---|
{tab}

Das Protokoll wird als Hash-Kette geführt. Letzter Kettenwert: `{letzter[0] if letzter else '-'}`.
Auf Wunsch lege ich die Schreiben im Wortlaut vor; ihre Prüfsummen stimmen mit der Tabelle überein.

## Bitte

Ich bitte die Behörde zu prüfen, ob {a.broker} seine Pflichten nach Art. 12, 15 und 17 DSGVO erfüllt hat,
und mich über das Ergebnis zu informieren.

Hinweis: Dies ist ein automatisch erzeugter Entwurf. Bitte alle Angaben vor dem Absenden prüfen.
"""
    ziel = a.ausgabe or "beschwerde-" + re.sub(r"\W+", "-", a.broker).strip("-") + ".md"
    Path(ziel).write_text(text, encoding="utf-8")
    print("Geschrieben:", ziel)

def cmd_kettenexport(a):
    """Schreibt die Hash-Kette als TSV-Datei, damit unabhängige Prüfer (Ordner referenz/) sie kontrollieren können."""
    c = db()
    rows = c.execute("SELECT broker,art,am,frist,inhalt_hash,kette FROM log WHERE kette IS NOT NULL ORDER BY id").fetchall()
    for r in rows:
        if any(("\t" in str(x)) or ("\n" in str(x)) or ("\r" in str(x)) for x in r):
            sys.exit("Ein Feld enthält Tab oder Zeilenumbruch, Export nicht möglich.")
    with open(a.datei, "w", encoding="utf-8", newline="") as f:
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")
    print(f"{len(rows)} Einträge nach {a.datei} geschrieben.")

def cmd_status(a):
    c = db(); heute = date.today().isoformat()
    tot = c.execute("SELECT COUNT(*) FROM broker").fetchone()[0]
    sent = c.execute("SELECT COUNT(*) FROM log WHERE art='erstanfrage'").fetchone()[0]
    ant = c.execute("SELECT COUNT(*) FROM log WHERE art='erstanfrage' AND antwort IS NOT NULL").fetchone()[0]
    late = c.execute("SELECT COUNT(*) FROM log WHERE art='erstanfrage' AND antwort IS NULL AND frist<?", (heute,)).fetchone()[0]
    print(f"Broker: {farbe(tot, GOLD)} | gesendet: {farbe(sent, GOLD)} | beantwortet: {farbe(ant, GRUEN)} | "
          f"überfällig: {farbe(late, ROT if late else GRUEN)}")

def cmd_nachfassen(a):
    p, c = lade_profil(), db(); heute = date.today().isoformat()
    q = """SELECT l.broker,l.am,b.email,b.region,b.sprache FROM log l JOIN broker b ON b.name=l.broker
           WHERE l.art='erstanfrage' AND l.antwort IS NULL AND l.frist<?
           AND l.broker NOT IN (SELECT broker FROM log WHERE art='nachfassen')"""
    rows = c.execute(q, (heute,)).fetchall()
    print(f"{len(rows)} überfällig")
    for n, am, mail, reg, spr in rows:
        b = dict(name=n, email=mail, region=reg, sprache=spr)
        subj, body, _ = brief(p, b, True, am)
        print(f"- {n} <{mail}>")
        if a.echt:
            pw = os.environ.get("SCHLUSSSTRICH_SMTP_PASS") or sys.exit("SCHLUSSSTRICH_SMTP_PASS fehlt")
            s = p["smtp"]
            with smtplib.SMTP(s["host"], s["port"]) as srv:
                srv.starttls(context=ssl.create_default_context()); srv.login(s["user"], pw)
                m = EmailMessage(); m["From"] = p["daten"]["E-Mail"]; m["To"] = mail
                m["Subject"] = subj; m.set_content(body); srv.send_message(m)
            protokolliere(c, n, "nachfassen", heute, heute, subj, body)
            c.commit(); time.sleep(a.pause)

def cmd_export(a):
    """Ohne SMTP: erzeugt eine HTML-Seite mit mailto-Links zum Versenden aus deinem eigenen Mailprogramm."""
    p, c = lade_profil(), db()
    items = []
    for b in offen(c, a):
        s, t, _ = brief(p, b)
        link = f"mailto:{b['email']}?subject={quote(s)}&body={quote(t)}"
        items.append(f"<li><a href='{html.escape(link)}'>{html.escape(b['name'])}</a></li>")
    out = Path(a.ausgabe)
    out.write_text("<meta charset=utf-8><title>Schlussstrich</title><h1>Schlussstrich</h1><ul>"
                   + "".join(items) + "</ul>", encoding="utf-8")
    print("Geschrieben:", out)

def cmd_antworten(a):
    """Liest IMAP-Posteingang und markiert Broker, die geantwortet haben."""
    p, c = lade_profil(), db()
    pw = os.environ.get("SCHLUSSSTRICH_SMTP_PASS") or sys.exit("SCHLUSSSTRICH_SMTP_PASS fehlt")
    m = imaplib.IMAP4_SSL(a.imap); m.login(p["smtp"]["user"], pw); m.select("INBOX")
    n = 0
    for name, mail in c.execute("SELECT name,email FROM broker").fetchall():
        dom = mail.split("@")[1]
        _, ids = m.search(None, "FROM", f'"{dom}"')
        if ids[0].split():
            c.execute("UPDATE log SET antwort=? WHERE broker=? AND art='erstanfrage' AND antwort IS NULL",
                      (date.today().isoformat(), name)); n += 1
    c.commit(); m.logout(); print(f"{n} Broker haben geantwortet.")

def main():
    ap = argparse.ArgumentParser(prog="schlussstrich", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=__version__)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("init").set_defaults(f=cmd_init)
    s = sp.add_parser("import"); s.add_argument("datei"); s.add_argument("--streng", action="store_true"); s.set_defaults(f=cmd_import)
    for name, f in (("vorschau", cmd_vorschau), ("senden", cmd_senden), ("export", cmd_export)):
        s = sp.add_parser(name); s.add_argument("--limit", type=int, default=None); s.set_defaults(f=f)
        if name == "senden": s.add_argument("--echt", action="store_true"); s.add_argument("--pause", type=float, default=5)
        if name == "export": s.add_argument("--ausgabe", default="schlussstrich.html")
    sp.add_parser("status").set_defaults(f=cmd_status)
    sp.add_parser("pruefen").set_defaults(f=cmd_pruefen)
    s = sp.add_parser("auskunft"); s.add_argument("--limit", type=int, default=None)
    s.add_argument("--echt", action="store_true"); s.add_argument("--pause", type=float, default=5)
    s.set_defaults(f=cmd_auskunft)
    s = sp.add_parser("register"); s.add_argument("datei")
    s.add_argument("--spalte-name"); s.add_argument("--spalte-email")
    s.add_argument("--quelle", default="https://cppa.ca.gov/data_broker_registry")
    s.set_defaults(f=cmd_register)
    sp.add_parser("pruefkette").set_defaults(f=cmd_pruefkette)
    s = sp.add_parser("kettenexport"); s.add_argument("datei"); s.set_defaults(f=cmd_kettenexport)
    s = sp.add_parser("beschwerde"); s.add_argument("broker"); s.add_argument("--ausgabe")
    s.set_defaults(f=cmd_beschwerde)
    s = sp.add_parser("nachfassen"); s.add_argument("--echt", action="store_true")
    s.add_argument("--pause", type=float, default=5); s.set_defaults(f=cmd_nachfassen)
    s = sp.add_parser("antworten"); s.add_argument("--imap", required=True); s.set_defaults(f=cmd_antworten)
    if len(sys.argv) == 1:
        banner(); ap.print_help(); return
    if sys.argv[1] in ("-h", "--help"):
        banner()
    a = ap.parse_args(); a.f(a)

if __name__ == "__main__":
    main()
