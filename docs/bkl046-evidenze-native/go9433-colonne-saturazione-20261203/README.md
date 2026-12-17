# BKL-046 · NGC 104 · Esclusione delle colonne con saturazione full well

Si riproduce il fit ePSF a centro fisso delle ali in GO-9433. Per ogni stella si trovano le colonne con DQ 256 entro 6 pixel dal centro arrotondato della posa lunga. Le stesse colonne relative sono escluse dal fit della posa corta e lunga. La seconda variante toglie anche una colonna per lato. Entrambe conservano la radiale 3 < r ≤ 6 pixel e la correzione PAM.

| Visita e maschera | Coppie confrontabili | P90 iniziale | P90 con esclusione | P90 con apertura sulla scia |
| --- | ---: | ---: | ---: | ---: |
| 01, colonne | 63 | 15,27% | 15,40% | 1,68% |
| 95, colonne | 64 | 20,53% | 22,67% | 1,78% |
| 01, colonne più margine | 63 | 15,27% | 20,09% | 1,68% |
| 95, colonne più margine | 63 | 16,55% | 27,78% | 1,79% |

Il P90 è calcolato sullo scarto assoluto da uno del rapporto di flussi normalizzato per durata. La visita 95 con margine confronta tutti e tre i metodi sulle stesse 63 stelle. Entrambe le esclusioni peggiorano il P90 in ciascuna visita. Il controllo si limita a questa ePSF, a questa regola di maschera e alla coorte con scia di carica misurabile. Nessuna prova PixInsight e nessuna chiusura scientifica.

Per riprodurre, passare a verifica.py lo script e il rapporto congelati del fit delle ali, i nove ingressi del fit precedente, un nuovo percorso per la ripetizione del rapporto precedente e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. Le due ripetizioni coincidono byte per byte. [Fit delle ali](../go9433-ali-sature-20261203/README.md)
