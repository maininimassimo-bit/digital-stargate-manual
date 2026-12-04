# 30 Dor A826 — doppietto OH dopo bias, gain e flat

La posa cielo ESO di 300 s è stata riletta con la calibrazione originale di traccia e lunghezza d’onda. Sono stati riprodotti i 96 risultati grezzi dei due IFU, usando il medesimo centro prefissato di 6568,780 Å e gli stessi quattro controlli spettrali. I due master ESO integrali sono stati riletti con gli SHA-256 già pubblicati. Il riscontro archivia anche gli hash delle finestre DATA e DQ effettivamente impiegate.

La misura accoppia le stesse coordinate in tutte le varianti. Esclude i pixel segnalati nei master o con flat non positivo, applica il master bias in ADU, converte con il gain FITS del quadrante e divide per il master flat. Tre stime indipendenti dell’overscan verticale usano mediane per riga e polinomi di grado 1, 2 e 5. Questo controllo di sensibilità non replica il rifiuto CPL o l’intera selezione dell’ordine della riduzione ESO.

| IFU | Eccesso grezzo a supporto comune (ADU) | Mediana bias/gain/flat senza overscan (conteggi) | Mediana con overscan (conteggi) | Slice con eccesso positivo dopo correzione |
|---|---:|---:|---:|---:|
| 01 | 332,0 | 241,54 | 239,49 | 48/48 |
| 24 | 372,875 | 270,80 | 276,22 | 48/48 |

Con la stima di grado 2 le mediane dei controlli a −8, −4, +4 e +8 Å sono rispettivamente −3,86, −40,80, −30,01 e +6,02 conteggi nell’IFU 01 e −3,62, −49,60, −31,33 e +6,04 nell’IFU 24. La presenza del picco nella posa cielo è stabile rispetto alle correzioni provate. Restano da riprodurre la correzione d’illuminazione, la calibrazione di flusso e il modello effettivamente sottratto in ogni posa scientifica. Il residuo nel cubo finale resta da attribuire.

Due esecuzioni hanno prodotto lo stesso JSON. Il rapporto dettagliato e gli ingressi sono conservati su H:.

[Grezzi cielo e illuminazione e riscontro precedente](../bkl046-30dor-a826-grezzi-cielo-illuminazione-20261204/README.md)
