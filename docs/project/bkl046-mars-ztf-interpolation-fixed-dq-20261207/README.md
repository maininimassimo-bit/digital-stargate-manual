# BKL-046 — Sensibilità numerica all'interpolazione con DQ comune

Sulle stesse pose ZTF di Orion e M20 si confrontano l'interpolazione bilineare e l'interpolazione cubica separabile di Keys con a = −0,5. Il test copre 0,025 e 0,100 pixel, otto direzioni storiche e i due angoli aggiuntivi 247,5 e 303,75 gradi. Le due alternative ricevono lo stesso guadagno del 2%, lo stesso fondo di 25 DN e la stessa maschera DQ, ottenuta dall'unione dei pixel contribuenti. Per ogni spostamento, entrambe misurano esattamente le stesse sorgenti. Il supporto varia fra le direzioni.

| Campo | Raggio | P90 massimo a 0,100 px bilineare, pp | Cubica, pp | Casi con P90 minore, su 20 |
| --- | ---: | ---: | ---: | ---: |
| Orion | 3 px | 1,3724 | 0,6442 | 20 |
| Orion | 7 px | 0,1810 | 0,1352 | 20 |
| M20 | 3 px | 1,6241 | 0,9271 | 18 |
| M20 | 7 px | 0,6498 | 0,5186 | 20 |

Il P90 è calcolato sull'errore assoluto nella stima del guadagno. Il rapporto conserva anche P90 e mediana della differenza appaiata fra i due stimatori. Le sorgenti ammesse per caso sono 129–193 in Orion e 264–302 in M20. I controlli a spostamento zero riproducono 224 e 307 sorgenti e la prova con rampa affine verifica entrambe le interpolazioni e la propagazione DQ.

Il confronto mostra una dipendenza dal metodo numerico anche a supporto uguale. I conteggi per angolo e ampiezza riusano le stesse pose. La maschera più larga cambia il campione rispetto alla precedente prova bilineare. Restano da verificare il metodo effettivamente usato in una prova nativa, il suo supporto e la trasferibilità delle soglie. Nessuna prova nativa e nessuna chiusura scientifica.

Per riprodurre da DSG-Shared, eseguire misura.py con Python 3.12 passando il rapporto a 32 direzioni e il percorso di uscita. Il programma verifica il rapporto precedente e il sorgente dello stimatore congelato. Due esecuzioni hanno prodotto gli stessi byte. [Rapporto a 32 direzioni](../bkl046-mars-registration-interleaved-angles-20261207/riscontro.json)
