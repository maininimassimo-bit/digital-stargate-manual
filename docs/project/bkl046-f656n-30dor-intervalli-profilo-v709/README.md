# BKL-046 · Trasferimento degli intervalli del profilo stellare v709

I residui delle due coppie originarie di 30 Doradus forniscono 133 stelle Gaia distinte per stimare due correzioni dell'incertezza del profilo stellare. Il rango fissato è 128. Per ogni stella si usa il punteggio peggiore fra le coppie che la contengono. Il modello scalare ottiene moltiplicatori di 20,15 e 21,75 rispetto a sigma diagonale per Gauss e Moffat. Il modello con termine additivo ottiene dispersioni in log flusso di 0,240 e 0,238. Questi parametri descrivono il campione di calibrazione. [Protocollo](protocollo.md) · [Metodo v707](../bkl046-f656n-30dor-profilo-stellare-v707/README.md)

| Coppia riservata | Stelle comuni ai metodi | ID già usati nella calibrazione | ID residui |
| --- | ---: | ---: | ---: |
| ib6wd2btq e ib6wd3fdq | 92 | 74 | 18 |
| ib6wd5gdq e ib6wd7hdq | 101 | 87 | 14 |

Entrambe le coppie scendono sotto il minimo di 20 stelle fissato prima del calcolo. Condividono inoltre 13 delle stelle residue. Il verificatore registra supporto insufficiente e omette copertura, ampiezza e punteggio di intervallo. La disgiunzione delle esposizioni v708 è confermata, ma la sovrapposizione delle stelle impedisce la verifica del trasferimento con questo criterio. La valutazione va condotta su un campo indipendente con supporto sufficiente. [Esposizioni v708](../bkl046-f656n-30dor-visite-riservate-v708/ingressi.json) · [Riscontro](riscontro.json)

Per il replay passare a verifica.py la radice dell'archivio BKL-046 e il percorso dei pacchetti Python usati in v708. Due esecuzioni con OPENBLAS_NUM_THREADS=1 hanno prodotto lo stesso JSON. Nessuna prova nativa e nessuna chiusura scientifica.