# BKL-046. Sensibilità fotometrica al bias di DECam S12

Sei pose pubbliche in banda r del programma 2014A-0415, con tre pose da 160 s del 21 luglio e tre da 200 s del 25 luglio. Le coppie interne alle due sequenze hanno 43–167 sorgenti corrispondenti per amplificatore. Geometria, binning, guadagni, FPA e firmware coincidono con v456. Tutti gli estratti S12 hanno DATASUM valido e CHECKSUM combinato difforme. [Archivio NOIRLab](https://astroarchive.noirlab.edu/)

| Misura | Intervallo osservato |
|---|---:|
| P95 della variazione di flusso, sorgenti da 2.000 a 10.000 ADU | 0,211–0,446% |
| P95 della variazione di flusso, sorgenti oltre 10.000 ADU | 0,035–0,100% |
| P95 della dispersione fra pose con sola sottrazione dell’overscan | 7,843–11,709% |
| Variazione della dispersione aggiungendo una delle due mappe | −0,302…+0,243 punti percentuali |

Ognuna delle mappe riduce il P95 della dispersione in 7 dei 12 confronti e lo aumenta negli altri 5. Il segno variabile e la separazione temporale fra zero e pose di cielo limitano l’interpretazione alla sensibilità del flusso nel regime misurato. Il confronto mantiene fissi rilevamento, apertura, stima locale del fondo e normalizzazione fra pose. Non applica flat-field o calibrazione fotometrica assoluta. Per la complementarità fra correzione di area e fotometria ad apertura, vedere la documentazione dello strumento. [Guida DECam](https://www.ctio.noirlab.edu/noao/sites/default/files/DECam/DECamUG_v2.0.5-ARW.pdf#page=25)

Le esecuzioni da H: e K: fisico hanno prodotto JSON identici. La consegna usa gli estratti ricevuti dall’endpoint HDU. La modalità alternativa di estrazione dall’originale è stata verificata in replica con un FITS archiviato. Nessuna prova nativa o chiusura scientifica.
