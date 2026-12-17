# BKL-046 — Decisione sulla correzione r con validazione interna v412

La stima e la decisione si svolgono sui tre CCD di calibrazione. A rotazione ne vengono usati due per stimare l'offset r e il terzo per verificare l'RMS. La correzione r si attiva solo quando tutti e tre i confronti interni migliorano. Gli offset finali sono le mediane sui tre CCD di calibrazione. Il quarto CCD rimane escluso sia dalla decisione sia dalla stima.

| Campo ed esposizione g | Attiva r | Salta r | Rispetta il criterio sul CCD escluso |
| --- | ---: | ---: | ---: |
| NGC1365 1162304 | 0 | 4 | 4/4 |
| NGC1365 1163250 | 1 | 3 | 3/4 |
| NGC1365 1168157 | 4 | 0 | 4/4 |
| NGC5128 733633 | 0 | 4 | 4/4 |
| NGC55 580309 | 4 | 0 | 4/4 |
| NGC300 466807 | 4 | 0 | 4/4 |
| Totale | 13 | 11 | 23/24 |

Il caso che fallisce è S12 di NGC1365, esposizione g 1163250. I tre controlli interni migliorano r, mentre sul CCD escluso l'RMS r cresce da 0,078482 a 0,078750 mag. Gli altri due indicatori migliorano. Su tutte le sei coppie, la correzione in g soltanto supera 24 confronti su 24 e quella sempre in due bande 20 su 24. La regola condizionale riduce i peggioramenti osservati rispetto alla correzione sempre attiva, e conserva comunque un peggioramento. Il criterio stretto non è superato.

Il controllo riproduce gli RMS già pubblicati con tolleranza assoluta di 10⁻¹² mag per l'ordine di somma delle stelle rilette dai JSON. Le due repliche della nuova analisi sono identiche byte per byte. I campioni alimentano una diagnosi esplorativa, con stelle e calibrazioni condivise fra confronti. Nessuna qualifica scientifica o prova nativa.
