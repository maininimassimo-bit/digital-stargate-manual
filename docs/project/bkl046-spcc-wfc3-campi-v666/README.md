# BKL-046 — Campi WFC3 osservati nei tre filtri narrowband

Il censimento v666 parte dalle esposizioni scientifiche WFC3/UVIS pubbliche. Cerca per ogni puntamento F656N due puntamenti dello stesso programma, nei filtri F502N e F673N, ciascuno entro 60 secondi d'arco. Le tre risposte contengono 3.365 record complessivi, dei quali 3.298 soddisfano i controlli di rilascio, posizione e durata. Si trovano 36 gruppi programma–bersaglio in 28 programmi. Il criterio di vicinanza genera candidati. [Ricerca delle missioni MAST](https://outerspace.stsci.edu/spaces/MASTDOCS/pages/104958260/Mission%2BSearch%2BGuide)

| Campo | Programma | Prodotti con header verificato | Posa F502N / F656N / F673N | Punti comuni del chip 2 |
| --- | ---: | --- | --- | ---: |
| NGC 1850 | 11923 | FLT, finestra 1024 × 1024 | 22 / 155 / 21 s | 2.550 su 2.601 |
| Omega Centauri | 17693 | FLC, chip 4096 × 2051 | 350 / 350 / 350 s | 2.331 su 2.601 |

I sei prefissi FITS verificano programma, filtro, posa e tipo di immagine. Per NGC 1850 sono stati letti i prodotti FLT, disponibili nell'archivio consultato. Le frazioni derivano da punti su una griglia interna all'header SCI del chip 2 con WCS TAN/SIP, senza le tabelle aggiuntive di distorsione. Sono una verifica geometrica preliminare. Mancano copertura delle maschere DQ, saturazione, associazioni Gaia XP, isolamento delle sorgenti e conteggi fotometrici. La coincidenza geometrica non dimostra l'indipendenza della calibrazione.

Le richieste, i risultati originali e i prefissi FITS sono custoditi su H:. Il replay della ricerca riproduce lo stesso JSON. Il secondo verificatore rilegge i prefissi con SHA-256 fissato. Nessuna chiusura scientifica è attribuita a questo incremento.