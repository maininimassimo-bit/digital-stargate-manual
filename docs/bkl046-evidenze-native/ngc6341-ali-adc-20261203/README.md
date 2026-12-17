# BKL-046 · NGC 6341 · Fit delle ali dei nuclei con saturazione A/D

La verifica riproduce le misure dei due riferimenti brevi per 307 candidati con bit 2048 nella posa lunga. Adatta il modello ACS F606W pre-SM4 nelle ali di ciascuna delle tre immagini, con fondo costante. Usa soltanto gli offset interi con DQ zero in tutte le pose fra 3 e 6 pixel dal centro arrotondato, escludendo il raggio 3 e richiedendo almeno 32 pixel. Riusa la ricerca del centro di GO-9433 per la variante libera. Le ampiezze sono normalizzate per durata senza correzione PAM.

| Nucleo a 90 s e fit | Terne valide / candidati | Entro il 10% da entrambe le pose corte | P90 assoluto, 90 s vs 5 s | P90 assoluto, 90 s vs 0,5079 s |
| --- | ---: | ---: | ---: | ---: |
| 2048 senza 4096, centro fisso | 123/123 | 22 | 31,75% | 59,97% |
| 2048 senza 4096, centro libero | 93/123 | 15 | 24,17% | 57,88% |
| 2048 con 4096, centro fisso | 183/184 | 25 | 112,88% | 90,29% |
| 2048 con 4096, centro libero | 158/184 | 13 | 82,00% | 78,84% |

Con centro fisso, confrontando i due riferimenti brevi sulle stesse stelle, il P90 passa dal 7,67% al 46,91% senza bit 4096 e dal 5,98% al 34,40% con tale bit quando si usano le sole ali al posto del nucleo. Il solo confronto tra pose brevi mostra quindi che l'instabilità non dipende interamente dai pixel A/D nella posa lunga. I risultati con centro libero includono più rifiuti e non identificano un miglioramento sulla stessa coorte. Nessuna prova del flusso assoluto, nessuna esecuzione PixInsight, nessuna chiusura scientifica.

Per riprodurre, passare a verifica.py lo script e il rapporto congelati dei due riferimenti brevi, lo script delle ali GO-9433, gli ingressi della verifica dei due riferimenti brevi, un nuovo percorso per il rapporto precedente e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. Due esecuzioni hanno prodotto rapporti byte per byte identici. [Due riferimenti brevi](../ngc6341-riferimenti-adc-20261203/README.md)
