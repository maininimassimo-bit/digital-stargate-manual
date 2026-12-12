# BKL-046 · Trasferimento della stima del rumore in apertura su IC 1805

Il replay da raw riproduce il rapporto regionale precedente. Mantiene le larghezze dei kernel fissate su M8–M20. Per ciascuna parità CFA e calibrazione, una regione del sensore resta esclusa dalla stima. Le finestre 7 × 7 di una stella rimangono tutte nello stesso gruppo. Il confronto usa somme compensate del fondo con nuclei 3 × 3 e 5 × 5.

La tabella riporta la mediana dell’errore assoluto logaritmico tra dispersione prevista e osservata, su 32 combinazioni per metodo e apertura. Valori minori indicano una scala più vicina a quella osservata fuori dalla regione di stima.

| Metodo | Nucleo | Sole varianze dei pixel | Covarianza dalle altre regioni | Fattore da M8–M20 |
| --- | --- | ---: | ---: | ---: |
| Bilineare | 3 × 3 | 0,405 | 0,184 | 0,219 |
| Bilineare | 5 × 5 | 0,270 | 0,209 | 0,224 |
| Deposito 1 px, filtrato | 3 × 3 | 0,381 | 0,176 | |
| Deposito 1 px, filtrato | 5 × 5 | 0,221 | 0,190 | |
| Deposito 0,7 px, filtrato | 3 × 3 | 0,358 | 0,180 | |
| Deposito 0,7 px, filtrato | 5 × 5 | 0,174 | 0,225 | |

Per il bilineare 3 × 3, la covarianza locale migliora 28 combinazioni su 32. Il fattore importato da M8–M20 ne migliora 27 su 32. Per il deposito filtrato da 0,7 px a 5 × 5, l’errore mediano cresce usando la covarianza delle altre regioni. Il rapporto conserva ogni ripartizione, la frazione di somme entro ±1,96 deviazioni previste e gli scarti medi di fondo.

I due campi hanno sequenze di posa distinte. All’interno di IC 1805 le regioni condividono le esposizioni e possono condividere struttura residua. Il confronto misura le differenze fra metà delle pose alla risoluzione appaiata in raggio RMS. Restano aperti il rumore intrinseco del rivelatore, il confronto a PSF equivalente, l’iniezione di flusso prima della ricostruzione e la prova nativa.

Riproduzione con Python 3.12. Passare a verifica.py una cartella di uscita vuota, la radice O: dei rapporti congelati, i pacchetti Python e il percorso delle DLL Visual C++ già presenti in PixInsight. PixInsight non viene avviato.
