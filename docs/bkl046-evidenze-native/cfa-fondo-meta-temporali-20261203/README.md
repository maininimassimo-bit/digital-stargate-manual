# BKL-046 — fondo CFA trasferito tra metà temporali

Il replay rilegge le pose CFA originali e riproduce i risultati a scala fissata su IC 1805 e M8–M20. Confronta la mediana dell’anello della metà bersaglio, la mediana dell’altra metà e la stessa mediana trasferita con uno shift robusto misurato sui pixel appaiati dell’anello. Valuta ciascuna stima sulle finestre 3 × 3 a (±11, ±11), escluse dall’anello e dall’apertura. L’ala comprende 6–8 pixel nativi.

| Campo e metrica P90 | Mediana locale | Trasferimento diretto | Trasferimento con shift |
| --- | ---: | ---: | ---: |
| IC 1805, residuo esterno (ADU) | 13,61 | 13,72 | 13,95 |
| IC 1805, variazione della frazione d’ala (punti percentuali) | 2,92 | 2,81 | 2,88 |
| M8–M20, residuo esterno (ADU) | 116,10 | 115,25 | 115,47 |
| M8–M20, variazione della frazione d’ala (punti percentuali) | 8,21 | 7,83 | 8,02 |

Le stime sono appaiate sulle stesse 2.048 finestre di IC 1805 e 1.700 di M8–M20. Per l’ala si usano i denominatori positivi in tutti e tre i metodi, 2.048 e 1.680 rispettivamente. Le metà sono disgiunte per pose luminose, condividono maestri di calibrazione e osservano lo stesso cielo. La misura controlla la ripetibilità temporale del fondo locale, senza fornire un riferimento ottico assoluto o una replica nativa. L’aggiunta dello shift non migliora in modo sistematico le due metriche.

Per riprodurre usare verifica.py con IC1805 o M8_M20 seguito dagli argomenti del replay originale del campo e da un nuovo percorso di output. I due rapporti compressi contengono le singole misure. [Verifica con le finestre esterne](../cfa-fondo-finestre-esterne-due-campi-20261203/README.md)
