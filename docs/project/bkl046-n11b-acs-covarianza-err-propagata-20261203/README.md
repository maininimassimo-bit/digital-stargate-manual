# BKL-046 — Propagazione della covarianza FLC nelle misure N11B F660N

Per le quattro geometrie già congelate e per le due sorgenti si è misurata la risposta a ogni impulso di ingresso scalato per ERR, usando lo stesso Drizzle Square, la stessa maschera, lo stesso fondo piano e lo stesso rapporto di aperture 0,10″/0,25″. Il contributo lineare è stato verificato trasformando direttamente un vettore misto. I due modelli di sensibilità usano le correlazioni misurate a sei ritardi interi per ciascuna coppia FLC–CCD nelle finestre meno disperse, con clipping a 4 e 6 MAD scalate. Le quattro esposizioni sono trattate come indipendenti tra loro. Le matrici di correlazione usate hanno spettro strettamente positivo nell'immersione periodica.

| Sorgente | Visita | ERR diagonale in ingresso | Modelli con 6 ritardi | Differenza osservata |
| --- | --- | ---: | ---: | ---: |
| 4662155977299073920 | 01 | 5,38–5,58 pp | 5,88–6,19 pp | 11,97–13,30 pp |
| 4662155977299073920 | 02 | 6,63–6,83 pp | 7,02–7,28 pp | 5,63–7,36 pp |
| 4662155977262805504 | 01 | 0,66–0,70 pp | 0,72–0,77 pp | 1,21–1,48 pp |
| 4662155977262805504 | 02 | 0,72–0,75 pp | 0,77–0,80 pp | 0,04–0,20 pp |

La colonna con ERR diagonale è il riferimento lineare deterministico di questa prova. Comprende le correlazioni di uscita generate da Drizzle. Per la sorgente bersaglio, aggiungere le correlazioni di ingresso aumenta la deviazione standard condizionale del 9,2–11,1% nella visita 01 e del 5,7–6,7% nella visita 02. La differenza della visita 01 resta maggiore del contributo ERR calcolato in tutte le geometrie. Il confronto non assegna significatività statistica, perché non include incertezza della centratura e del fondo, struttura residua, o una covarianza assoluta convalidata intorno alla sorgente.

Le due esecuzioni hanno prodotto lo stesso JSON. SHA-256 `5c1d8198eb299ff9a3fd85be309a95a34d38f7d2e7ef493d17f2335cd0d7cbe9`. Nessuna esecuzione PixInsight o chiusura scientifica.
