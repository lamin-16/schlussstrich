# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16

# Referenz-Prüfer in Crystal. Nutzung: pruefkette DATEI
require "digest/sha256"

if ARGV.size != 1
  STDERR.puts "Nutzung: pruefkette DATEI"
  exit 2
end

prev = ""
n = 0
File.read(ARGV[0]).each_line do |zeile|
  next if zeile.empty?
  f = zeile.split('\t')
  if f.size != 6
    puts "ungueltig #{n + 1}"
    exit 2
  end
  n += 1
  roh = [prev, f[0], f[1], f[2], f[3], f[4]].join("|")
  if Digest::SHA256.hexdigest(roh) != f[5]
    puts "unterbrochen #{n}"
    exit 1
  end
  prev = f[5]
end
puts "intakt #{n}"
