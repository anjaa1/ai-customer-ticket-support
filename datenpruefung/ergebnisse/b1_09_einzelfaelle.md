# B1-09 · Frühsignale V17 für 10 Tickets nachvollzogen

Werte von Support reference count / UIS / Symptom Severity (1–3) zum Zeitpunkt Anlegen + 0, 1, 7 Tage.
**original** = Team-Code (v17), **korrigiert** = mit `skipna=False`, **hand** = unabhängig je Ticket aus der Historie.
Fett: Team-Code weicht von der Hand-Rechnung ab.

Ergebnis: 90 von 90 Werten stimmen zwischen Hand-Rechnung und korrigierter Fassung überein. Der Team-Code liegt bei den betroffenen Tickets 11-mal daneben, bei den nicht betroffenen 0-mal.

## JSDCLOUD-9888 (betroffen)

| Feld | 0 Tage | 1 Tag | 7 Tage |
|---|---|---|---|
| support_refs | **1 → 0** | 1 | 1 |
| uis | 0 | 0 | 0 |
| severity | 1 | 1 | 1 |

Historie: support_refs nach 0.1 T.: – → 1; support_refs nach 244.62 T.: 1 → 2

## ID-7737 (betroffen)

| Feld | 0 Tage | 1 Tag | 7 Tage |
|---|---|---|---|
| support_refs | **12 → 0** | 12 | 12 |
| uis | 0 | 0 | 0 |
| severity | 1 | 1 | 1 |

Historie: support_refs nach 0.77 T.: – → 12; support_refs nach 8.77 T.: 12 → 15; support_refs nach 11.77 T.: 15 → 16; support_refs nach 13.77 T.: 16 → 17; support_refs nach 14.77 T.: 17 → 18; support_refs nach 15.77 T.: 18 → 20; support_refs nach 19.77 T.: 20 → 21; support_refs nach 26.77 T.: 21 → 23; support_refs nach 33.77 T.: 23 → 24; support_refs nach 34.77 T.: 24 → 25; support_refs nach 36.77 T.: 25 → 26; support_refs nach 43.77 T.: 26 → 28

## JRASERVER-72189 (betroffen)

| Feld | 0 Tage | 1 Tag | 7 Tage |
|---|---|---|---|
| support_refs | **1 → 0** | 1 | 1 |
| uis | **2 → 0** | **2 → 0** | **2 → 0** |
| severity | 1 | 1 | 1 |

Historie: support_refs nach 0.14 T.: – → 1; support_refs nach 178.33 T.: 1 → 2; uis nach 179.15 T.: – → 2; uis nach 212.16 T.: 2 → 1; uis nach 244.19 T.: 1 → 2; uis nach 249.15 T.: 2 → 1; uis nach 290.15 T.: 1 → 2; uis nach 291.18 T.: 2 → 4

## BCLOUD-21124 (betroffen)

| Feld | 0 Tage | 1 Tag | 7 Tage |
|---|---|---|---|
| support_refs | 0 | 1 | 1 |
| uis | **23 → 0** | **23 → 0** | 23 |
| severity | 1 | 1 | 1 |

Historie: support_refs nach 0.96 T.: – → 1; uis nach 1.73 T.: – → 23; uis nach 160.79 T.: 23 → 24; uis nach 194.82 T.: 24 → 23736; uis nach 196.79 T.: 23736 → 23737; uis nach 197.79 T.: 23737 → 23747; uis nach 198.79 T.: 23747 → 23767; uis nach 199.79 T.: 23767 → 23786; uis nach 200.79 T.: 23786 → 23815; uis nach 203.79 T.: 23815 → 23864; uis nach 204.79 T.: 23864 → 23902; uis nach 205.79 T.: 23902 → 23950; uis nach 207.89 T.: 23950 → 24

## ID-7677 (betroffen)

| Feld | 0 Tage | 1 Tag | 7 Tage |
|---|---|---|---|
| support_refs | **1 → 0** | **1 → 0** | **1 → 0** |
| uis | 0 | 0 | 0 |
| severity | 1 | 1 | 1 |

Historie: support_refs nach 48.71 T.: – → 1; support_refs nach 55.54 T.: 1 → 2; support_refs nach 71.04 T.: 2 → 3; support_refs nach 79.21 T.: 3 → 4; support_refs nach 83.83 T.: 4 → 5; support_refs nach 97.06 T.: 5 → 6

## MIG-617 (nicht betroffen)

| Feld | 0 Tage | 1 Tag | 7 Tage |
|---|---|---|---|
| support_refs | 0 | 1 | 1 |
| uis | 0 | 0 | 0 |
| severity | 1 | 1 | 1 |

Historie: support_refs nach 0.56 T.: – → 1

## BSERV-12957 (nicht betroffen)

| Feld | 0 Tage | 1 Tag | 7 Tage |
|---|---|---|---|
| support_refs | 0 | 1 | 1 |
| uis | 0 | 0 | 1 |
| severity | 1 | 1 | 1 |

Historie: support_refs nach 0.96 T.: – → 1; uis nach 1.8 T.: – → 1

## JRACLOUD-76707 (nicht betroffen)

| Feld | 0 Tage | 1 Tag | 7 Tage |
|---|---|---|---|
| support_refs | 0 | 1 | 1 |
| uis | 0 | 0 | 0 |
| severity | 1 | 1 | 1 |

Historie: support_refs nach 0.24 T.: – → 1

## JSDCLOUD-10624 (nicht betroffen)

| Feld | 0 Tage | 1 Tag | 7 Tage |
|---|---|---|---|
| support_refs | 0 | 1 | 1 |
| uis | 0 | 0 | 0 |
| severity | 1 | 1 | 1 |

Historie: support_refs nach 0.32 T.: – → 1

## JSDCLOUD-10343 (nicht betroffen)

| Feld | 0 Tage | 1 Tag | 7 Tage |
|---|---|---|---|
| support_refs | 0 | 0 | 1 |
| uis | 0 | 0 | 0 |
| severity | 1 | 1 | 1 |

Historie: support_refs nach 1.0 T.: – → 1
