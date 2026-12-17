# BKL-046 · Struttura locale dopo il raccordo dei nuclei saturi ACS

La prova aggiunge una diagnostica dei massimi locali alla ricomposizione gia verificata. La scelta del raccordo e il risultato fotometrico precedente sono stati riprodotti esattamente. I massimi sono cercati entro 8 pixel, con tutti gli otto vicini validi, e abbinati uno a uno entro 1,5 px al riferimento breve.

| Campo, soglia 20% del picco del riferimento | Somma diretta | Strategia con raccordo |
| --- | ---: | ---: |
| NGC288, configurazioni con almeno un massimo non abbinato | 26/52 | 14/52 |
| NGC288, configurazioni con almeno un massimo di riferimento assente | 6/52 | 2/52 |
| NGC104, configurazioni con almeno un massimo non abbinato | 0/4 | 2/4 |

A NGC288 lo spostamento del massimo principale supera un pixel in 24 configurazioni con la somma diretta e in 20 con la strategia. La mediana e di un pixel in entrambi i casi. Le soglie 10% e 30% danno la stessa direzione per i conteggi NGC288. Il caso NGC104 usa una sola sorgente e quattro configurazioni dipendenti. I conteggi descrivono picchi locali, senza attribuzione a oggetti astrofisici. Restano aperti profili estesi e prova PixInsight.

Riprodurre passando a picchi.py la radice con i pacchetti ACS originali e il riscontro.json della prova BKL046-ACS-Raccordo-Supporto-Senza-Riferimento-20261207. Usare OPENBLAS_NUM_THREADS=1. Il programma rifiuta qualsiasi variazione dei dati originali di supporto e flusso. Due esecuzioni hanno prodotto gli stessi byte.