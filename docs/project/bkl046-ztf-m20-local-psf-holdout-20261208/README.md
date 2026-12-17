# BKL-046 · ZTF M20, modello stellare locale con stelle escluse dal fit

Per ciascuna visita il generatore riproduce le misure stellari precedenti e riallinea le immagini delle stelle al centroide mediante interpolazione bilineare. Normalizza il flusso entro 5″ e costruisce un modello mediano con almeno tre stelle per pixel. Per ogni prova esclude una stella intera dal modello e confronta previsione e osservazione sullo stesso supporto valido. [Protocollo](protocollo.json) · [Misura precedente](../bkl046-ztf-m20-local-stellar-psf-20261208/README.md)

Tutte le 56 visite hanno un modello e verifiche su stelle escluse, per 681 confronti stella-visita.

| Grandezza | Errore assoluto mediano | 90º percentile |
| --- | ---: | ---: |
| Larghezza equivalente dai secondi momenti | 0,050″ | 0,170″ |
| Rapporto tra gli assi | 0,020 | 0,058 |
| Frazione di flusso fra 3″ e 5″ | 1,46 punti percentuali | 6,76 punti percentuali |

Il controllo riguarda stelle selezionate, ricampionate allo stesso modo del modello e osservate nelle stesse visite. Il test copre la fotometria entro 5″. Resta da verificare la convoluzione locale sul supporto del fondo e l'effetto delle ali oltre tale raggio. I modelli conservano esplicitamente i pixel per cui manca supporto. [Riscontro e modelli](riscontro.json)

Due esecuzioni hanno prodotto JSON identici. Per riprodurre, eseguire il generatore con questa directory, gli ingressi del piano completo, l'archivio estratto della misura stellare locale, la directory del protocollo gaussiano, il campionatore locale 2019 e un nuovo percorso di uscita. Nessuna prova nativa o chiusura scientifica. [Piano e FITS](../bkl046-ztf-m20-complete-frozen-cohort-20261208/README.md)