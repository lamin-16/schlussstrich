-- SPDX-License-Identifier: Apache-2.0
-- Copyright (c) 2026 lamin-16
-- Nützliche Abfragen: sqlite3 ~/.schlussstrich/verlauf.db < sql/abfragen.sql

-- Überfällige Anfragen (Frist vorbei, keine Antwort)
SELECT broker, am, frist FROM log
WHERE art='erstanfrage' AND antwort IS NULL AND frist < date('now')
ORDER BY frist;

-- Broker ohne jede Anfrage
SELECT name, email FROM broker
WHERE name NOT IN (SELECT broker FROM log);

-- Übersicht je Region
SELECT b.region, COUNT(*) AS gesamt,
       SUM(l.antwort IS NOT NULL) AS beantwortet
FROM broker b LEFT JOIN log l ON l.broker=b.name AND l.art='erstanfrage'
GROUP BY b.region;
