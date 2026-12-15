// SPDX-License-Identifier: Apache-2.0
// Copyright (c) 2026 lamin-16

// Referenz-Prüfer in D. Nutzung: pruefkette DATEI
import std.stdio;
import std.file : readText;
import std.string : splitLines;
import std.array : split, join;
import std.digest : toHexString, LetterCase;
import std.digest.sha : sha256Of;
import core.stdc.stdlib : exit;

void main(string[] args)
{
    if (args.length != 2)
    {
        stderr.writeln("Nutzung: pruefkette DATEI");
        exit(2);
    }
    string prev = "";
    int n = 0;
    foreach (zeile; readText(args[1]).splitLines())
    {
        if (zeile.length == 0)
            continue;
        auto f = zeile.split('\t');
        if (f.length != 6)
        {
            writeln("ungueltig ", n + 1);
            exit(2);
        }
        n++;
        auto roh = [prev, f[0], f[1], f[2], f[3], f[4]].join("|");
        auto h = toHexString!(LetterCase.lower)(sha256Of(roh)).idup;
        if (h != f[5])
        {
            writeln("unterbrochen ", n);
            exit(1);
        }
        prev = f[5];
    }
    writeln("intakt ", n);
}
