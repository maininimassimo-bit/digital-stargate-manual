# BKL-046 · NGC 6341 · Fotometria con maschere DQ

La verifica riproduce la selezione dalla posa da 5 s e confronta le ampiezze ePSF nelle pose del 2002 da 5 s e 90 s, normalizzate per il tempo. Si usa il modello ACS/WFC F606W pre-SM4, con posizione, ampiezza e fondo costante adattati ai pixel validi entro 3 pixel dal centro arrotondato. Il fit richiede almeno 22 pixel validi e rifiuta nuclei con bit di saturazione 256 o 2048. Nessun pixel viene sovrascritto. [Definizioni DQ ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions)

| Misura | Coppie valide / candidate | Entro il 5% | Entro il 10% | P90 dello scarto assoluto |
| --- | ---: | ---: | ---: | ---: |
| 4096 nella posa lunga | 32/33 | 25 | 32 | 6,59% |
| Controlli integri, fit completo | 310/312 | 300 | 310 | 3,81% |
| Stessi controlli, maschera trasferita | 310/312 | 287 | 309 | 4,49% |

Nei controlli si sceglie la maschera osservata sullo stesso chip con la fase subpixel più vicina e la si applica al nucleo della posa lunga. Il P90 della variazione assoluta di ampiezza dovuta alla sola rimozione è 2,32%. La coorte reale era già selezionata per avere i due centroidi del 2006. La selezione delle maschere nei controlli non appaia luminosità, affollamento o orientamento. Il dato misura l'accordo con una sola posa corta, senza convalida su flusso assoluto, saturazione o altri campi.

Due esecuzioni hanno prodotto byte identici. Per riprodurre, passare a verifica.py lo script e il rapporto congelati della coorte da posa corta, compare_epsf.py, il FITS della ePSF pre-SM4, quindi gli stessi sei ingressi della verifica della coorte e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. Nessuna prova PixInsight e nessuna chiusura scientifica. [Diagnosi DQ precedente](../ngc6341-dq-rifiuti-20261203/README.md)
