// SPDX-License-Identifier: Apache-2.0
// Copyright (c) 2026 lamin-16

// Referenz-Prüfer in Go. Nutzung: pruefkette DATEI
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"os"
	"strings"
)

func main() {
	if len(os.Args) != 2 {
		fmt.Fprintln(os.Stderr, "Nutzung: pruefkette DATEI")
		os.Exit(2)
	}
	daten, err := os.ReadFile(os.Args[1])
	if err != nil {
		fmt.Fprintln(os.Stderr, "Datei nicht lesbar")
		os.Exit(2)
	}
	prev := ""
	n := 0
	for _, zeile := range strings.Split(string(daten), "\n") {
		zeile = strings.TrimSuffix(zeile, "\r")
		if zeile == "" {
			continue
		}
		f := strings.Split(zeile, "\t")
		if len(f) != 6 {
			fmt.Println("ungueltig", n+1)
			os.Exit(2)
		}
		n++
		roh := strings.Join([]string{prev, f[0], f[1], f[2], f[3], f[4]}, "|")
		h := sha256.Sum256([]byte(roh))
		if hex.EncodeToString(h[:]) != f[5] {
			fmt.Println("unterbrochen", n)
			os.Exit(1)
		}
		prev = f[5]
	}
	fmt.Println("intakt", n)
}
