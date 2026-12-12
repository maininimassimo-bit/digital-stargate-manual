# BKL-046 · NGC 6341 · Diagnosi DQ dei rifiuti nella posa lunga

La verifica riproduce integralmente il rapporto della coorte selezionata dalla posa da 5 s e registra i flag nel nucleo e il supporto dell'anello di fondo nella posa da 90 s. Le osservazioni avvengono sugli stessi pixel della funzione di centroide congelata. I flag sono letti senza alterare la maschera né le decisioni originali.

| Coorte | Rifiuti QUALITY | Flag nel nucleo | Bit 2048 | Bit 4096 | Anello insufficiente |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tutti i rifiuti QUALITY | 442 | 442 | 319 | 292 | 2 |
| Con due centroidi validi nel 2006 | 44 | 44 | 3 | 36 | 0 |

Il bit 2048 indica saturazione del convertitore A/D. Il bit 4096 indica il rifiuto segnato da AstroDrizzle nella procedura di riconoscimento dei raggi cosmici. I conteggi per bit si sovrappongono. Nei 44 casi osservabili nel 2006, 33 hanno soltanto il bit 4096 nel nucleo e 3 hanno sia 4096 sia 2048. Questo separa i candidati alla misura con pixel mascherati dai casi con saturazione A/D. Il flag 4096, da solo, non verifica l'origine fisica del difetto. [Definizioni DQ di ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions)

Nessun flusso è stato ricostruito e nessuna nuova prova PixInsight è stata eseguita. La corrispondenza tra epoche resta una candidatura. Le due ripetizioni hanno prodotto risultati byte per byte identici.

Per riprodurre, passare a verifica.py il precedente verifica.py e il relativo riscontro.json, quindi gli stessi sei ingressi della verifica precedente e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. [Verifica della coorte](../ngc6341-coorte-posa-corta-20261203/README.md)
