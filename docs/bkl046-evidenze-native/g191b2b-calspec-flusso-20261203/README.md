# BKL-046 · G191B2B · Confronto della scala di flusso F606W con CALSPEC

Il confronto ricalcola la media fotonica F606W dagli spettri CALSPEC modello e osservato con la curva statica WFC1. Le medie riproducono il precedente fascicolo e valgono 5,45331 e 5,45089 × 10⁻¹⁴ erg cm⁻² s⁻¹ Å⁻¹. Per i conteggi misurati si riusano le aperture PAM da 20 pixel, PHOTFLAM specifico di ciascuna posa e la frazione di energia racchiusa ACS/WFC F606W di 0,946. [Fotometria ACS](https://hst-docs.stsci.edu/acsdhb/chapter-5-acs-data-analysis/5-1-photometry)

| Coorte | Scarto da CALSPEC conservando i valori DQ 256 | Scarto escludendo DQ 256 nella posa satura |
| --- | ---: | ---: |
| Riferimento breve 9661 | −0,23% a −0,19% | Non applicabile |
| Posa satura 9661, gain 4 | −1,36% a −1,20% | −57,73% a −57,59% |
| Due pose sature 10374, gain 2 | −1,47% a −0,06% | −27,65% a −15,30% |
| Due pose sature 10054, gain 2 | −0,57% a +0,06% | −14,68% a −14,04% |

Gli estremi includono le due stime del fondo e i due spettri. I cinque FLT saturi riguardano una sola stella con saturazione full well. G191B2B appartiene al sistema degli standard usati per calibrare ACS. Le due versioni CALSPEC condividono la scala. Il confronto verifica la compatibilità con quella scala, con risposta statica e correzione di apertura tabulata. Restano aperti un riferimento indipendente dal sistema di calibrazione, i casi A/D e la validazione nativa. [Calibrazione fotometrica ACS](https://www.stsci.edu/files/live/sites/www/files/home/hst/documentation/instrument-science-reports-isrs/_documents/isr2008.pdf)

Per riprodurre, passare a verifica.py le dipendenze NumPy 2.3.5 e Astropy 7.2.0, l'archivio colore CALSPEC, il rapporto congelato F606W gain2 e un nuovo output. Due esecuzioni hanno prodotto byte identici. Nessuna prova PixInsight e nessuna chiusura scientifica.
