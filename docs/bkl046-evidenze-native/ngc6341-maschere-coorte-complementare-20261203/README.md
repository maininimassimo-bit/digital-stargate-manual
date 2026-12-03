# BKL-046 · NGC 6341 · Verifica della fotometria mascherata sulla coorte complementare

Il controllo riusa il fit ePSF congelato, riproduce il risultato precedente e applica lo stesso stimatore ai 66 nuclei con il solo bit DQ 4096 che non avevano entrambi i centroidi del 2006. La coorte è disgiunta a livello di candidati e condivide le immagini ACS del 2002. Il rapporto confronta 90 s contro 5 s dopo la normalizzazione alla durata.

| Campione | Fit validi / candidati | Entro il 5% | Entro il 10% | P90 dello scarto assoluto |
| --- | ---: | ---: | ---: | ---: |
| Due centroidi nel 2006, controllo precedente | 32/33 | 25 | 32 | 6,59% |
| Coorte complementare complessiva | 66/66 | 57 | 66 | 5,30% |
| Nessun centroide con impronta univoca in entrambe | 40/40 | 35 | 40 | 5,09% |
| Un centroide con impronta univoca in entrambe | 2/2 | 2 | 2 | 1,77% |
| Impronta non disponibile o non univoca in almeno una posa | 24/24 | 20 | 24 | 5,55% |

Sul campo risultano 98 misure valide su 99 candidati, 82 entro il 5% e 98 entro il 10%. Le percentuali misurano la ripetibilità fra le sole immagini del 2002. L'assenza del bit di saturazione nel nucleo è un criterio di selezione. Restano aperte la generalizzazione ad altri campi, la misura dei nuclei con flag di saturazione e la verifica del flusso assoluto. Nessuna prova nativa e nessuna chiusura scientifica.

Per riprodurre, passare a verifica.py lo script e il rapporto congelati della prova precedente, tutti gli ingressi della prova precedente, un nuovo percorso per la ripetizione del rapporto precedente e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. I due rapporti complementari osservati coincidono byte per byte. [Prova di partenza](../ngc6341-flusso-mascherato-20261203/README.md)
