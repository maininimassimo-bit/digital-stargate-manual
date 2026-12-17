# BKL-046 · Confronto temporale su GD153 e confronto a chip uguale con GRW+70°5824

Ho riletto le quattro terne di GD153 già ammesse nel controllo a centro previsto dalle altre bande. Sono dodici FITS del programma 11450, due dithering in ognuna delle visite iaah12 e iaah14, tutti su UVIS1. Ho ricostruito i tassi di conteggio dai flussi d’apertura, verificato le intestazioni e applicato la stessa correzione tabulata per energia racchiusa usata per GRW+70°5824. La risposta nominale e le tre perturbazioni storiche sono calcolate per l’epoca di ogni singola esposizione. [Selezione GD153](../bkl046-gd153-relative-center-control-v1/README.md) · [Metodo e dati GRW+70°5824](../bkl046-wfc3-grw70-epoch-throughput-v1/README.md)

Le date delle pose di GD153 vanno da MJD 55026,51 a 55054,31. La correzione temporale cambia le previsioni di al massimo 0,142 millimagnitudini. A raggio 10 pixel, per il modello ufficiale le differenze assolute fra i due dither della stessa visita vanno da 2,67 a 18,13 millimagnitudini. Questi sono scarti osservati, senza una stima probabilistica delle incertezze.

Il confronto sullo stesso chip usa due visite fisiche per stella. Aggrega con la mediana dei residui firmati entro la visita e poi calcola la mediana dei residui assoluti tra visite. I residui riportati qui sono quelli del modello ufficiale a raggio 10 pixel. L’ultima coppia di colonne indica quale configurazione ha il valore numerico più piccolo fra le quattro.

| Colore | GD153, ufficiale | GRW+70°5824, ufficiale | Minimo GD153 | Minimo GRW+70°5824 |
| --- | ---: | ---: | --- | --- |
| F438W − F606W | 8,35 mmag | 20,10 mmag | Ufficiale | Ufficiale e solo filtro 002 |
| F438W − F814W | 3,92 mmag | 7,47 mmag | Ufficiale | Entrambi i componenti 002 |
| F606W − F814W | 6,32 mmag | 20,01 mmag | Ufficiale e sola QE 002 | Ufficiale e sola QE 002 |

Le parità usano una tolleranza numerica di 10⁻⁶ mmag. Il confronto a chip uguale mantiene distinte le stelle, le visite, i dither e i raggi. La diversa graduatoria per F438W − F814W, insieme alla dispersione tra dither, lascia aperta la scelta di un modello valido sull’intero dominio. Tutti e tre i rapporti sono stati riprodotti byte per byte. L’asse FILTER_COLOR/2 resta aperto. [Rapporto GD153](riscontro.json) · [Confronto UVIS1](confronto-UVIS1.json)
