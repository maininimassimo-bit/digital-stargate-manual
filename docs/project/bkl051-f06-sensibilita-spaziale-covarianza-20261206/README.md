# BKL-051 F06 · Sensibilità spaziale della covarianza nei flat di settembre

Il controllo rilegge 16 flat e 20 dark originali del 16 settembre, in quattro gruppi di esposizione. Riproduce il risultato sul fotogramma intero prima di confrontare le griglie 4×4 e 8×8. Usa soltanto i prodotti fra pixel appartenenti alla stessa regione, con la proiezione di riga e colonna e la correzione IID stimate sul fotogramma intero. Per ogni flat mantiene le 15 assegnazioni di coppie dark disgiunte dello stesso filtro e durata.

| Ritardo | Segno della covarianza dopo escludere una regione | Intervallo complessivo ADU² |
| --- | --- | ---: |
| Orizzontale 1 | Positivo in tutte le 9.600 configurazioni | 674,33 … 1.107,05 |
| Orizzontale 2 | Negativo in tutte le 9.600 configurazioni | −533,55 … −135,52 |
| Verticale 1 | Entrambi i segni | −164,74 … 236,20 |

Dentro le singole regioni cambiano segno anche i ritardi orizzontali. Sulla griglia 8×8 le configurazioni locali a ritardo orizzontale uno sono negative in 885 casi su 7.680. L'effetto osservato sul supporto esteso sopravvive quindi alla rimozione di ogni singola regione, mentre resta eterogeneo alla scala locale.

Le due esecuzioni hanno impronte identiche. Le 9.600 combinazioni riusano le stesse esposizioni e non sono osservazioni indipendenti. La prova non fornisce un intervallo di confidenza, non misura il guadagno fisico e non identifica la causa della covarianza. Resta necessaria la prova controllata con camera e monitor.
