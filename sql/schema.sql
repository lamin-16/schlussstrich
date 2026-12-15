-- SPDX-License-Identifier: Apache-2.0
-- Copyright (c) 2026 lamin-16
-- Schlussstrich: Schema des lokalen Verlaufs (SQLite)
CREATE TABLE IF NOT EXISTS broker (
    name    TEXT PRIMARY KEY,
    email   TEXT NOT NULL,
    region  TEXT DEFAULT 'eu',
    sprache TEXT DEFAULT 'de'
);
CREATE TABLE IF NOT EXISTS log (
    id      INTEGER PRIMARY KEY,
    broker  TEXT,
    art     TEXT,      -- 'erstanfrage' | 'nachfassen'
    am      TEXT,      -- ISO-Datum
    frist   TEXT,      -- ISO-Datum
    antwort TEXT       -- ISO-Datum oder NULL
);
CREATE INDEX IF NOT EXISTS idx_log_broker ON log(broker, art);
