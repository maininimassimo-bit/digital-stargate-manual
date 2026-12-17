# BKL-046 — File di conoscenza N11B F660N

Cinque riscontri sulle esposizioni ACS di N11B sono stati riletti byte per byte da H: e dai rispettivi commit. Il [manifest](conoscenza.json) collega ciascuna fonte agli assi della [matrice v697](../bkl046-matrice-chiusura-v697/README.md) e conserva il rimando alla sintesi precedente.

| Ambito | Evidenza acquisita | Verifica residua |
| --- | --- | --- |
| Drizzle e pesi | Quattro cambi di segno del contrasto in F660N sopravvivono al confronto sul supporto comune. Le singole esposizioni producono contrasti di entrambi i segni. | Su campi e visite indipendenti, separare geometria, pesi e rigetto a scala comune. |
| Incertezza | La covarianza introdotta dal ricampionamento aumenta la deviazione standard prevista di 1,11–1,42 volte rispetto a trattare i pixel di uscita come indipendenti. Il modello assume ERR diagonale in ingresso. | Misurare la covarianza in ingresso e confrontare su dati indipendenti. |
| Profilo e fondo | Su otto aperture e quattro modelli del fondo, la variazione della frazione di flusso nel nucleo conserva segno opposto nelle due visite per la sorgente esaminata. Ampiezza e attribuzione al flusso cumulato dipendono dal modello e dal raggio. | Verificare centri, profili e corone con riferimenti fotometrici e controlli tenuti fuori dalla taratura. |
| Confronto nativo | Questa integrazione riguarda misure offline. | Ripetere i casi discriminanti nella build 1719 dopo ammissione canonica e conservare anche fallimenti e casi indeterminati. |

La matrice resta aperta su 7 famiglie, 25 assi e 19 criteri finali. I 4.920 requisiti censiti restano nel perimetro di consegna. L'aggiornamento non registra chiusure scientifiche.
