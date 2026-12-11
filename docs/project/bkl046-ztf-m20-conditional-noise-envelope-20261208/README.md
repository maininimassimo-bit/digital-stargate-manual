# BKL-046 · ZTF M20, distribuzione condizionata del residuo di rumore

Si simulano 512 realizzazioni gaussiane indipendenti a monte, con varianza per pixel pari al segnale non negativo diviso per il guadagno del FITS. Le convoluzioni mascherate e le risposte fra scale usano gli stessi coefficienti della misura. Ogni pixel condiviso riusa la stessa realizzazione fra le posizioni e le scale. La media simulata di ciascuna coppia è stata verificata contro la previsione analitica e il rapporto di propagazione è riprodotto byte per byte. [Protocollo](protocollo.json) · [Propagazione analitica](../bkl046-ztf-m20-propagated-shot-noise-20261208/README.md)

La soglia è il 95% della massa valida. Si confrontano la mediana dei residui osservati, cioè la differenza dal valore atteso per coppia, e la distribuzione simulata della stessa mediana.

| Gruppo | Coppie | Mediana residua osservata (DN²) | Fascia centrale simulata del 95% (DN²) | Simulazioni con valore assoluto almeno pari all'osservato |
| --- | ---: | ---: | ---: | ---: |
| Luna alta | 13 | +0,551 | −0,413 … +0,407 | 4 / 512 |
| Controlli | 4 | −0,168 | −0,402 … +0,399 | 207 / 512 |

La mediana lunare cade oltre la fascia centrale di questo modello. La fascia è condizionata alle immagini osservate, ai kernel stimati, alle maschere e al guadagno adottato. Il conteggio simulato misura la sensibilità a quel modello. Restano aperti la covarianza strumentale a monte, la struttura residua, l'incertezza del modello PSF e l'attribuzione causale. [Riscontro](riscontro.json)

Due esecuzioni hanno prodotto lo stesso file. Per riprodurre, passare al generatore questa directory, gli ingressi del piano completo, l'archivio estratto dei modelli locali, la directory del codice di convoluzione centrale, quella del codice di convoluzione locale, quella del protocollo gaussiano, quella della misura di rumore nativo, il campionatore locale 2019, la directory della misura dopo PSF, quella della propagazione analitica e un percorso d'uscita nuovo. Nessuna prova nativa o chiusura scientifica.