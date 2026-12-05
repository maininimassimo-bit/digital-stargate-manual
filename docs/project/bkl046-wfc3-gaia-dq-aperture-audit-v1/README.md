# BKL-046 · Origine dei veti DQ nelle pose ripetute

Sono state rieseguite le 72 misure sulle otto sorgenti Gaia del Quintetto di Stephan, tre bande e tre terne. L'audit registra i pixel nella prima regione che attiva un rifiuto DQ o ERR. Registra separatamente flag DQ, valori SCI non finiti e incertezze ERR non finite o non positive, mantenendo inalterate le soglie. Tolte le annotazioni di audit, il rapporto riprodotto coincide per intero con il rapporto precedente.

| Posa / filtro | Rifiuti DQ o ERR | Solo DQ 16 | DQ 256 |
|---|---:|---:|---:|
| Replica precedente, F438W | 5 | 5 | 0 |
| Replica precedente, F606W | 8 | 7 | 1 |
| Replica precedente, F814W | 7 | 7 | 0 |
| Replica successiva, F438W | 4 | 4 | 0 |
| Replica successiva, F606W | 4 | 4 | 0 |
| Replica successiva, F814W | 3 | 3 | 0 |
| Totale | 31 | 30 | 1 |

I 31 rifiuti contano 49 occorrenze di pixel con il bit 16, pixel caldo stabile, e una con il bit 256, saturazione a pieno pozzo. Ogni rifiuto osservato in queste categorie è dovuto a DQ. Nei rifiuti di apertura, i valori ERR dei pixel controllati sono tutti finiti e positivi. Le regioni non raggiunte dal protocollo e i veti per ambiguità o isolamento non entrano nel conteggio. Le occorrenze di pixel possono ripetersi tra esposizioni e non rappresentano il numero di difetti fisici distinti.

Questo risultato permette di progettare un confronto mirato alla gestione dei pixel caldi nelle aperture. La qualità fotometrica di un'eventuale sostituzione rimane da verificare empiricamente e il caso saturo conserva il veto. Non sono state introdotte correzioni ai pixel. Le repliche dell'audit hanno prodotto gli stessi byte. Zero chiusure scientifiche.

Fonti [Definizione dei bit DQ WFC3, tabella 2.7](https://hst-docs.stsci.edu/wfc3dhb/chapter-2-wfc3-data-structure/2-2-wfc3-file-structure) · [Fotometria ripetuta, rapporto precedente](../bkl046-wfc3-gaia-held-out-color-repeat-v1/README.md).

