# BKL-046 · prova della scelta PSF su P330E

La regola fissata su GD153 e GRW+70°5824 sceglie l'ePSF a fuoco variabile per F438W e F814W sul chip 1. Ho applicato quella scelta a otto esposizioni P330E di due visite. Il fit usa soltanto i pixel validi del nucleo. Il fondo viene dall'anello esterno e gli errori si misurano sulle ali escluse dal fit. Ho mantenuto le esclusioni precedenti e l'astensione per il chip 2 e F606W.

| Banda | Rapporto ePSF/circolare, errore L2 dei pixel | Rapporto ePSF/circolare, errore del flusso nelle ali |
| --- | ---: | ---: |
| F438W | 0,84 | 1,15 |
| F814W | 0,79 | 1,69 |

Ogni valore e la mediana dei due rapporti per visita. Su nessuna delle quattro combinazioni visita e banda migliorano entrambi gli endpoint. La scelta trasferita riduce in mediana l'errore sui pixel e aumenta quello del flusso. Tutti gli otto fit circolari e sette fit ePSF arrivano al bordo della griglia di posizione. Il risultato riguarda pose P330E con maschere DQ nel nucleo e questa griglia finita. La precedente esclusione da fotometria ad apertura completa resta valida. Servono un confronto con posizione meglio vincolata, quantificazione dell'incertezza e una prova PixInsight ammessa.
