// SPDX-License-Identifier: Apache-2.0
// Copyright (c) 2026 lamin-16

// Referenz-Prüfer in V. Nutzung: pruefkette DATEI
module main

import os
import crypto.sha256

fn main() {
	if os.args.len != 2 {
		eprintln('Nutzung: pruefkette DATEI')
		exit(2)
	}
	text := os.read_file(os.args[1]) or {
		eprintln('Datei nicht lesbar')
		exit(2)
	}
	mut prev := ''
	mut n := 0
	for zeile in text.split_into_lines() {
		if zeile.len == 0 {
			continue
		}
		f := zeile.split('\t')
		if f.len != 6 {
			println('ungueltig ${n + 1}')
			exit(2)
		}
		n++
		roh := [prev, f[0], f[1], f[2], f[3], f[4]].join('|')
		if sha256.hexhash(roh) != f[5] {
			println('unterbrochen ${n}')
			exit(1)
		}
		prev = f[5]
	}
	println('intakt ${n}')
}
