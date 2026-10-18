# Entscheidungsvorlage: Projektfokus

`entscheidung_projektfokus.html` ist die Vorlage für den Team-Sync. Sie vergleicht sechs mögliche Aufgaben nach denselben gemessenen Kriterien und leitet daraus Story, Rechenbeispiel und Arbeitspakete ab.

- **Öffnen:** Datei im Browser öffnen. Es ist kein Server und keine Installation nötig.
- **Vorauswahl:** Die Empfehlungen sind vorausgewählt (Routing auf Produktfamilie und Komponente als Kern, Typ, Duplikate und Rückfragen als Ergänzung, Priorität als Grenze). Jede Auswahl lässt sich ändern. Die Änderungen speichert nur der eigene Browser.
- **Offen:** Das Einsatzszenario (Self-Service oder zentraler Eingang) ist nicht vorausgewählt. Ohne Wahl rechnet die Seite mit Self-Service.
- **Datenbasis:** Alle Werte stammen aus der explorativen Datenanalyse des Public Jira Dataset (Instanz Jira, Stand 2026-10-18). Die EDA selbst liegt in einem separaten Branch.
- **Rechenbeispiel:** Minuten je Fall, Stundensatz, Automatisierungsgrad und KI-Kosten sind Annahmen. Sie stehen unter der Vergleichstabelle und müssen noch mit Quellen belegt werden.

Quelle der Daten: Montgomery L., Lüders C., Maalej W. (2022): An Alternative Issue Tracking Dataset of Public Jira Repositories. MSR 2022. Daten unter CC BY 4.0.
