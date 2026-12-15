// SPDX-License-Identifier: Apache-2.0
// Copyright (c) 2026 lamin-16

// Schlussstrich (Go-Version): Löschanfragen an Datenbroker, eine Datei, nur Standardbibliothek.
// Nutzt dasselbe Profil wie die Python-Version: ~/.schlussstrich/profil.json
package main

import (
	"encoding/csv"
	"encoding/json"
	"fmt"
	"html"
	"mime"
	"net/smtp"
	"net/url"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"time"
)

type Profil struct {
	Name  string            `json:"name"`
	Daten map[string]string `json:"daten"`
	SMTP  struct {
		Host string `json:"host"`
		Port int    `json:"port"`
		User string `json:"user"`
	} `json:"smtp"`
}

type Broker struct {
	Name, Email, Region, Sprache, Quelle string
}

type Eintrag struct {
	Broker, Art, Am, Frist, Antwort string
}

type Zustand struct {
	Broker []Broker
	Log    []Eintrag
}

type Recht struct {
	Text  string
	Frist int
}

var recht = map[string]Recht{
	"eu":    {"DSGVO/GDPR, Art. 17 und Art. 21", 30},
	"us-ca": {"CCPA/CPRA, Cal. Civ. Code §1798.105", 45},
	"br":    {"LGPD, Art. 18", 15},
	"ca":    {"PIPEDA, Principle 4.3.8", 30},
}

const bodyDE = `Sehr geehrte Damen und Herren,

nach %s verlange ich die unverzügliche Löschung aller personenbezogenen Daten, die %s über mich gespeichert hat, und widerspreche jeder weiteren Verarbeitung, Weitergabe oder dem Verkauf.

Meine Angaben zur Zuordnung:
%s
Bitte bestätigen Sie die Löschung schriftlich innerhalb von %d Tagen und informieren Sie alle Empfänger, an die Sie meine Daten weitergegeben haben. Ausweisdokumente übermittle ich nicht; die obigen Angaben genügen zur Zuordnung.

Mit freundlichen Grüßen
%s
`

const bodyEN = `Dear Sir or Madam,

under %s, I request the immediate deletion of all personal data %s holds about me, and I object to any further processing, sharing or sale.

Details to locate my records:
%s
Please confirm deletion in writing within %d days and notify every recipient you passed my data to. I will not provide ID documents; the details above suffice to identify me.

Kind regards
%s
`

func home() string {
	if h := os.Getenv("SCHLUSSSTRICH_HOME"); h != "" {
		return h
	}
	u, _ := os.UserHomeDir()
	return filepath.Join(u, ".schlussstrich")
}

func fehler(err error) {
	if err != nil {
		fmt.Fprintln(os.Stderr, "Fehler:", err)
		os.Exit(1)
	}
}

func ladeProfil() Profil {
	var p Profil
	b, err := os.ReadFile(filepath.Join(home(), "profil.json"))
	if err != nil {
		fehler(fmt.Errorf("kein Profil gefunden (profil.json in %s)", home()))
	}
	fehler(json.Unmarshal(b, &p))
	return p
}

func ladeZustand() Zustand {
	var z Zustand
	if b, err := os.ReadFile(filepath.Join(home(), "zustand.json")); err == nil {
		fehler(json.Unmarshal(b, &z))
	}
	return z
}

func speichere(z Zustand) {
	fehler(os.MkdirAll(home(), 0o700))
	b, _ := json.MarshalIndent(z, "", "  ")
	fehler(os.WriteFile(filepath.Join(home(), "zustand.json"), b, 0o600))
}

func brief(p Profil, b Broker) (betreff, text string, frist int) {
	r, ok := recht[b.Region]
	if !ok {
		r = Recht{"geltende Datenschutzgesetze", 30}
	}
	keys := make([]string, 0, len(p.Daten))
	for k, v := range p.Daten {
		if v != "" {
			keys = append(keys, k)
		}
	}
	sort.Strings(keys)
	var sb strings.Builder
	for _, k := range keys {
		fmt.Fprintf(&sb, "  - %s: %s\n", k, p.Daten[k])
	}
	if b.Sprache == "en" {
		return "Deletion request and objection to sale of personal data – " + p.Name,
			fmt.Sprintf(bodyEN, r.Text, b.Name, sb.String(), r.Frist, p.Name), r.Frist
	}
	return "Löschungsverlangen und Widerspruch gegen Weiterverkauf – " + p.Name,
		fmt.Sprintf(bodyDE, r.Text, b.Name, sb.String(), r.Frist, p.Name), r.Frist
}

func offen(z Zustand, limit int) []Broker {
	gesendet := map[string]bool{}
	for _, e := range z.Log {
		if e.Art == "erstanfrage" {
			gesendet[e.Broker] = true
		}
	}
	var out []Broker
	for _, b := range z.Broker {
		if !gesendet[b.Name] {
			out = append(out, b)
		}
	}
	if limit > 0 && len(out) > limit {
		out = out[:limit]
	}
	return out
}

func importiere(datei string) {
	f, err := os.Open(datei)
	fehler(err)
	defer f.Close()
	rows, err := csv.NewReader(f).ReadAll()
	fehler(err)
	z := ladeZustand()
	vorhanden := map[string]bool{}
	for _, b := range z.Broker {
		vorhanden[b.Name] = true
	}
	n := 0
	for i, r := range rows {
		if i == 0 || len(r) < 2 || !strings.Contains(r[1], "@") || vorhanden[r[0]] {
			continue
		}
		b := Broker{Name: strings.TrimSpace(r[0]), Email: strings.TrimSpace(r[1]), Region: "eu", Sprache: "de"}
		if len(r) > 2 && r[2] != "" {
			b.Region = r[2]
		}
		if len(r) > 3 && r[3] != "" {
			b.Sprache = r[3]
		}
		if len(r) > 4 {
			b.Quelle = strings.TrimSpace(r[4])
		}
		z.Broker = append(z.Broker, b)
		vorhanden[b.Name] = true
		n++
	}
	speichere(z)
	fmt.Printf("%d Broker importiert.\n", n)
}

func senden(echt bool, limit int) {
	p, z := ladeProfil(), ladeZustand()
	pw := os.Getenv("SCHLUSSSTRICH_SMTP_PASS")
	if echt && pw == "" {
		fehler(fmt.Errorf("SCHLUSSSTRICH_SMTP_PASS fehlt"))
	}
	todo := offen(z, limit)
	fmt.Printf("%d Anfragen\n", len(todo))
	for _, b := range todo {
		betreff, text, frist := brief(p, b)
		if !echt {
			fmt.Println("würde senden:", b.Name)
			continue
		}
		if !strings.HasPrefix(b.Quelle, "http") {
			fmt.Println("übersprungen (keine Quelle):", b.Name)
			continue
		}
		msg := "From: " + p.Daten["E-Mail"] + "\r\nTo: " + b.Email +
			"\r\nSubject: " + mime.QEncoding.Encode("utf-8", betreff) +
			"\r\nMIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8\r\n\r\n" + text
		auth := smtp.PlainAuth("", p.SMTP.User, pw, p.SMTP.Host)
		addr := fmt.Sprintf("%s:%d", p.SMTP.Host, p.SMTP.Port)
		if err := smtp.SendMail(addr, auth, p.Daten["E-Mail"], []string{b.Email}, []byte(msg)); err != nil {
			fmt.Println("FEHLER", b.Name, err)
			continue
		}
		heute := time.Now()
		z.Log = append(z.Log, Eintrag{b.Name, "erstanfrage", heute.Format("2006-01-02"),
			heute.AddDate(0, 0, frist).Format("2006-01-02"), ""})
		speichere(z)
		fmt.Println("gesendet:", b.Name)
		time.Sleep(5 * time.Second)
	}
}

func exportiere(ziel string) {
	p, z := ladeProfil(), ladeZustand()
	var sb strings.Builder
	sb.WriteString("<meta charset=utf-8><title>Schlussstrich</title><h1>Schlussstrich</h1><ul>")
	for _, b := range offen(z, 0) {
		s, t, _ := brief(p, b)
		link := "mailto:" + b.Email + "?subject=" + url.PathEscape(s) + "&body=" + url.PathEscape(t)
		fmt.Fprintf(&sb, "<li><a href=\"%s\">%s</a></li>", html.EscapeString(link), html.EscapeString(b.Name))
	}
	sb.WriteString("</ul>")
	fehler(os.WriteFile(ziel, []byte(sb.String()), 0o644))
	fmt.Println("Geschrieben:", ziel)
}

func status() {
	z := ladeZustand()
	heute := time.Now().Format("2006-01-02")
	var gesendet, antwort, spaet int
	for _, e := range z.Log {
		if e.Art != "erstanfrage" {
			continue
		}
		gesendet++
		if e.Antwort != "" {
			antwort++
		} else if e.Frist < heute {
			spaet++
		}
	}
	fmt.Printf("Broker: %d | gesendet: %d | beantwortet: %d | überfällig: %d\n", len(z.Broker), gesendet, antwort, spaet)
}

func main() {
	if len(os.Args) < 2 {
		fmt.Println("Nutzung: schlussstrich <import DATEI|vorschau|senden [--echt]|export|status>")
		return
	}
	echt := len(os.Args) > 2 && os.Args[len(os.Args)-1] == "--echt"
	switch os.Args[1] {
	case "import":
		if len(os.Args) < 3 {
			fehler(fmt.Errorf("Datei fehlt"))
		}
		importiere(os.Args[2])
	case "vorschau":
		p, z := ladeProfil(), ladeZustand()
		if o := offen(z, 1); len(o) > 0 {
			s, t, _ := brief(p, o[0])
			fmt.Printf("An: %s\nBetreff: %s\n\n%s", o[0].Email, s, t)
		}
	case "senden":
		senden(echt, 0)
	case "export":
		exportiere("schlussstrich.html")
	case "status":
		status()
	default:
		fehler(fmt.Errorf("unbekannter Befehl: %s", os.Args[1]))
	}
}
