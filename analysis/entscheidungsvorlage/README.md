# Entscheidungsvorlage: Projektfokus

> **Stand vor dem Spike (2026-10-18), in Teilen überholt.** Die Vorlage beruht nur auf der EDA. Der Spike hat die Empfehlung danach geändert:
>
> | Aufgabe | Vorlage | Spike |
> |---|---|---|
> | Routing Produktfamilie | Kern | trägt grob: Jira-Familie oder anderes Produkt 81 % genau |
> | Routing Komponente | Kern | erst mit Kontext |
> | Ticket-Typ | Ergänzung | zu leicht gestellt, die KI hat nichts zu entscheiden (V15) |
> | Duplikate | Ergänzung | trägt als Vorschlag |
> | Rückfrage | Ergänzung | trägt nicht, Label ist eine Heuristik |
> | Priorität | Grenze | aus dem Text nicht; mit Support-Signalen nach 7 Tagen ja (V17) |
> | Severity | nicht enthalten | trägt aus dem Text, bestes Ergebnis im Spike |
>
> Maßgeblich ist [spike/README.md](../../spike/README.md). Die Vorlage bleibt als Nachweis der damaligen Entscheidung im Repository.

`entscheidung_projektfokus.html` ist die Vorlage für den Team-Sync. Sie vergleicht sechs mögliche Aufgaben nach denselben gemessenen Kriterien und leitet daraus Story, Rechenbeispiel und Arbeitspakete ab.

- **Öffnen:** Datei im Browser öffnen. Es ist kein Server und keine Installation nötig.
- **Vorauswahl:** Die Empfehlungen sind vorausgewählt (Routing auf Produktfamilie und Komponente als Kern, Typ, Duplikate und Rückfragen als Ergänzung, Priorität als Grenze). Jede Auswahl lässt sich ändern. Die Änderungen speichert nur der eigene Browser.
- **Offen:** Das Einsatzszenario (Self-Service oder zentraler Eingang) ist nicht vorausgewählt. Ohne Wahl rechnet die Seite mit Self-Service.
- **Datenbasis:** Alle Werte stammen aus der explorativen Datenanalyse des Public Jira Dataset (Instanz Jira, Stand 2026-10-18). Die EDA liegt im übergeordneten Ordner [analysis/](../).
- **Rechenbeispiel:** Minuten je Fall, Stundensatz, Automatisierungsgrad und KI-Kosten sind Annahmen. Sie stehen unter der Vergleichstabelle und müssen noch mit Quellen belegt werden.

Quelle der Daten: Montgomery L., Lüders C., Maalej W. (2022): An Alternative Issue Tracking Dataset of Public Jira Repositories. MSR 2022. Daten unter CC BY 4.0.
