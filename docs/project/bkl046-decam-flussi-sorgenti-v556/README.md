# DECam S12 — ripetibilità dei flussi di sorgenti

BKL-046, asse NOISE_FLUX/1. Misura sulle tre coppie InstCal in banda r già fissate in v518. Le sorgenti candidate sono picchi isolati rilevati nella posa di riferimento. Le posizioni vengono proiettate sulla seconda posa con le WCS FITS e misurate sulle due griglie native con aperture circolari di raggio 8 e 12 pixel. La selezione richiede pixel finiti con DQ 0 e peso positivo nelle aperture di entrambe le pose, oltre a un rapporto segnale-rumore diagonale di almeno 50 nella posa di riferimento a raggio 8.

Il fondo locale è stimato dalla media dei pixel validi dopo esclusione degli scarti nell’anello da 18 a 24 pixel. La varianza diagonale propaga sia i pesi nell’apertura sia il termine dell’anello. Per ogni raggio, le file pari di strisce del rivelatore determinano il rapporto di scala fra le pose. Le file dispari misurano la dispersione robusta delle differenze di flusso divise per i sigma combinati delle due pose.

| Programma | Sorgenti nel riferimento / nella verifica | Dispersione normalizzata a raggio 8 | Dispersione normalizzata a raggio 12 |
| --- | ---: | ---: | ---: |
| 2020B-0253 | 110 / 110 | 1,684 | 1,334 |
| 2021A-0244 | 58 / 66 | 1,264 | 1,401 |
| 2021A-0923 | 83 / 80 | 1,023 | 1,143 |

Un solo confronto su sei rientra nella tolleranza di ±10% rispetto alla dispersione unitaria. I tre programmi forniscono in totale 256 sorgenti di verifica per raggio. Per i sei confronti la frazione di differenze entro ±1 sigma è compresa fra il 46,4% e il 65,0%. Il P95 del residuo assoluto relativo di flusso è compreso fra il 2,75% e il 4,27%.

La selezione identifica picchi isolati con i criteri del protocollo. La natura stellare, la stabilità intrinseca e i residui di PSF o centraggio richiedono un controllo ulteriore. Le due aperture per sorgente sono correlate. La dispersione misura la ripetibilità combinata fra due pose e può includere covarianze del rumore e differenze fotometriche fra esposizioni. Non si aggiunge una correzione empirica di fondo o un termine di Poisson separato al prodotto ufficiale.

Due esecuzioni hanno prodotto lo stesso JSON. SHA-256 di `riscontro.json` `dce1adf27b2369a84f556d2de109c8d0add8ab2ae731dfeb6deaed745e630371`.
