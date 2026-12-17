# BKL-046 · Confronto appaiato delle ricostruzioni Bayer

Per ogni ricampionamento, tutti i metodi usano gli stessi indici delle stelle di stima. Ogni metodo conserva il proprio zero mediano calcolato sulla calibrazione A. I confronti usano il P90 dell'errore assoluto B−R sulle stelle di verifica fisse e, separatamente, il numero di stelle per cui l'errore diminuisce. Si riproducono i P90 congelati e i quantili marginali del precedente studio prima di calcolare le differenze appaiate.

| Campo e risposta ottica | P90 bilineare inferiore a drop 1 in A e B | P90 bilineare inferiore a drop 0,7 in A e B |
| --- | ---: | ---: |
| IC 1805, Canon 400–720 nm | 209 / 4.096 | 210 / 4.096 |
| M8–M20, Sony UV/IR + L-Pro | 4.096 / 4.096 | 4.096 / 4.096 |
| M8–M20, IMX571 Siril + L-Pro | 4.082 / 4.096 | 4.094 / 4.096 |

Escludendo a turno ciascuna regione di stima, il bilineare mantiene un P90 inferiore in tutte le combinazioni M8–M20 e superiore in tutte le combinazioni IC 1805. Nel confronto M8–M20 con tutte le stelle di stima l'errore individuale è inferiore per 12–14 stelle su 19, secondo risposta, metodo e metà di calibrazione. In IC 1805 l'errore individuale è inferiore per 1–2 stelle su 9.

Le frequenze sono condizionate a immagini, stelle di verifica e risposte ottiche fisse. I due campi hanno configurazioni ottiche diverse. La causa della differenza fra campi richiede ancora verifica su acquisizioni indipendenti e con una risposta strumentale misurata. L'asse FILTER_COLOR/3 resta aperto. Zero avvii nativi e zero chiusure scientifiche.

Il codice riprende il programma e il rapporto integri dello studio precedente. Passare a `verifica.py` le directory dei dati e di NumPy con `--sources` e `--packages` e indicare un nuovo file con `--output`.
