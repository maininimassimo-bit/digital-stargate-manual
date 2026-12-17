# BKL-046 · NGC 6341 · Controlli per i due riferimenti brevi A/D

La verifica riproduce le misure precedenti e applica lo stesso fit ePSF alle stelle con centroide valido nella posa da 90 s, quindi senza DQ nel nucleo. Il confronto usa le pose da 0,5079 s e 5 s dopo la normalizzazione alla durata. La trasformazione WCS del gruppo originario viene calcolata sui suoi stessi ingressi e quella dei controlli in un gruppo separato.

Su 1.085 controlli candidati, 844 producono due fit. Lo scarto mediano è −2,60% e il P90 assoluto è 12,13%. Tra i 241 rifiuti, 235 dipendono dal segnale nella posa subsecondo. Lo scarto negativo compare quindi anche tra i controlli integri, con selezione e luminosità diverse dalla coorte A/D.

| Coorte A/D | Misure con controllo comparabile | Controlli distinti | Mediana dello scarto A/D meno controllo |
| --- | ---: | ---: | ---: |
| Senza bit 4096 nella posa lunga | 15/123 | 11 | −1,71 punti percentuali |
| Con bit 4096 nella posa lunga | 6/184 | 6 | +3,51 punti percentuali |

I controlli devono trovarsi sullo stesso chip entro 512 pixel e avere un rapporto di ampiezza a 5 s compreso fra 1/1,2 e 1,2. Si sceglie il controllo con ampiezza più vicina e poi con distanza minore. È consentito riusare i controlli. La scarsa sovrapposizione impedisce di attribuire lo scarto a una causa o di applicare una correzione universale al riferimento breve. Nessuna misura di recupero della posa da 90 s, prova PixInsight o chiusura scientifica.

Riproduzione con verifica.py, passando prima lo script e il rapporto congelati dei due riferimenti brevi, gli undici ingressi del controllo precedente, un nuovo percorso per il rapporto precedente e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. Due esecuzioni hanno prodotto rapporti byte per byte identici. [Due riferimenti brevi](../ngc6341-riferimenti-adc-20261203/README.md)
