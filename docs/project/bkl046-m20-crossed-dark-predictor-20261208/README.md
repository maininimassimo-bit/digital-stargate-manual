# BKL-046 · Predittore scuro da una posa distinta nei terzetti M20

La prova confronta la previsione del contrasto luminoso con il livello della stessa posa scura sottratta oppure con quello dell'altra posa scura del terzetto. Ogni fit lascia fuori un quadrante intero. I due terzetti conservano il supporto comune originale con 1.786 e 1.582 punti. Per isolare il riuso della posa, il contrasto sottrae alternativamente uno dei due controlli scuri. Questo confronto diagnostico usa quindi riferimenti diversi dalla media o interpolazione del risultato precedente.

| Terzetto e posa sottratta | Solo posizione | Posizione e stessa posa | Posizione e altra posa |
| --- | ---: | ---: | ---: |
| 2024, precedente | 13,55 DN | 13,47 DN | 13,85 DN |
| 2024, successiva | 13,61 DN | 13,40 DN | 13,53 DN |
| 2026, precedente | 11,59 DN | 11,96 DN | 11,52 DN |
| 2026, successiva | 13,11 DN | 12,99 DN | 12,98 DN |

Le celle riportano la mediana delle quattro mediane di errore assoluto sui quadranti esclusi. Con la stessa posa, il coefficiente del livello scuro è negativo in 16 fit su 16 (da -0,513 a -0,202). Con la posa distinta è positivo in 15 fit su 16 (da -0,021 a +0,125). Il segno dipende dalla costruzione del predittore. Il confronto lascia aperti gli effetti della struttura del cielo, della distanza temporale fra pose e della risposta strumentale. È una misura descrittiva su due terzetti e non una stima del guadagno del sensore.

L'archivio include le dodici immagini e maschere originali e i lettori fissati per hash. Ripetere nella directory estratta con il runtime scientifico della VM.

    python -I -S -B misura.py . replica.json

Nessuna esecuzione PixInsight o chiusura scientifica. [Controllo precedente](../bkl046-m20-held-dark-level-predictor-20261208/README.md)
