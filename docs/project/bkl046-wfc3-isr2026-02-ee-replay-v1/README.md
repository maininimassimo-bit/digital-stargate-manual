# BKL-046 · Effetto delle tabelle di energia racchiusa STScI 2026

Il confronto ricalcola le correzioni di apertura 5→10 pixel a partire dai valori F814W dell'Appendice A del rapporto STScI ISR 2026-02. Per F438W e F606W conserva i valori 007 a piena precisione. Le due celle F814W per chip sono fissate esplicitamente nel protocollo. Il calcolo usa i tre decimali dell'appendice e valuta l'effetto di ±0,0005 per ciascuna cella. Il fascicolo separa la tabella del chip fisico dall'applicazione secondo la geometria STScI, UVIS2 per il campo intero e UVIS1 per la subarray C512A specificata.

| Chip | Correzione F814W 007 | Correzione da Appendice A | Differenza | Intervallo dovuto all'arrotondamento |
|---|---:|---:|---:|---:|
| UVIS1 | 82,74 mmag | 82,50 mmag | −0,24 mmag | −1,49 a +1,01 mmag |
| UVIS2 | 101,91 mmag | 82,12 mmag | −19,78 mmag | −21,03 a −18,54 mmag |

Il confronto è con gli esatti file 007 archiviati, mentre il rapporto STScI espone anche differenze arrotondate rispetto al proprio riferimento 2020. Il termine F438W−F606W è invariato. Le correzioni F438W−F814W e F606W−F814W secondo UVIS2 scendono entrambe di 19,78 mmag.

| Campione, tabella applicata | Colore | Errore assoluto mediano 007 | Appendice A | Senza correzione |
|---|---|---:|---:|---:|
| 47 Tucanae, 12 sorgenti su UVIS2 | F438W−F814W | 21,13 | 8,37 | 18,02 |
| 47 Tucanae, 12 sorgenti su UVIS2 | F606W−F814W | 27,43 | 7,65 | 4,93 |
| GRW70, cinque visite su UVIS2 | F438W−F814W | 5,35 | 14,43 | 27,01 |
| GRW70, cinque visite su UVIS2 | F606W−F814W | 13,49 | 7,21 | 12,83 |

Il rapporto conserva anche gli 11 casi di 47 Tucanae su UVIS1, gli altri standard, i P90 descrittivi e i risultati con il riferimento empirico precedente. Le visite delle stelle standard possono sovrapporsi ai dati di calibrazione STScI. Le sorgenti di 47 Tucanae fanno parte di una singola visita e non costituiscono altrettanti campi indipendenti. Per le 14 coppie diagnostiche a 35 e 350 secondi, la stessa correzione applicata alle due pose si cancella e il differenziale osservato resta uguale.

Il ricalcolo è stato ripetuto con rapporto identico byte per byte. La versione 2026 è trattata come confronto tracciato e non promossa a modifica della baseline o a ricalibrazione di dati. Zero chiusure scientifiche e zero esecuzioni native.

Fonti [Rapporto STScI 2026-02, Appendice A, tabelle 4 e 5](https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/wfc3/documentation/instrument-science-reports-isrs/_documents/2026/wfc3-isr-2026-02.pdf) · [Informazioni STScI sull'aggiornamento](https://www.stsci.edu/contents/news/wfc3-stans/wfc3-stan-issue-53-july-2026) · [Confronto 47 Tucanae a due durate](../bkl046-wfc3-47tuc-short-long-match-v1/README.md).

