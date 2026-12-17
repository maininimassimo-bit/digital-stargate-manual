# BKL-046 · Saturazione ACS e ricomposizione

| Controllo | Evidenza | Portata |
|---|---|---|
| G191B2B, F606W a gain 2 | Nelle quattro pose sature, il flusso integrato a 20 pixel si discosta al massimo dell'1,23% dal riferimento non saturo conservando DQ 256. Omettere DQ 256 solo nelle pose sature porta a circa 14–27% di flusso in meno. | Stessa stella, tre programmi nel confronto inclusa la coppia di controllo a gain 4. Cambiano anche epoca e configurazione. |
| G191B2B, rapporti fra bande | Il rapporto F606W/F660N supera CALSPEC dello 0,87–0,99% conservando DQ 256 e resta inferiore del 13,28–13,40% escludendolo. Il rapporto non saturo F658N/F660N si discosta dello 0,71–0,86%. | Curva di risposta statica, PHOTFLAM e correzione di apertura tabulata. I due spettri CALSPEC condividono la calibrazione. |
| ACS17656, ricomposizione | Con transizione da 3 pixel, l'errore assoluto di flusso sui pixel comuni passa da 6,24–9,34% a 0,04–1,83% con registrazione subpixel. | Il confronto incrociato usa 294 o 296 pixel su 317. Nessuna configurazione supera il 97% richiesto. |
| ACS17656, origine della perdita | Prima del ricampionamento, la posa primaria aveva 310 pixel comuni e la replica 300. Considerando soltanto FLT e la sua geometria, la primaria conserva 315 pixel dopo lo spostamento. | Il test di copertura in un solo prodotto non qualifica il confronto congiunto. |

Per i prossimi test, distinguere i flag di piena capacità del pixel dai flag di saturazione ADC. Tenere separati flusso integrato e recupero dei singoli pixel. Una stima fotometrica plausibile su supporto parziale non soddisfa il requisito di copertura. Prima del confronto fra ricomposizioni verificare guida e riferimento indipendente, geometria e supporto comune. Conservare anche i casi respinti e le esclusioni dovute alle maschere.

Il [file di conoscenza](BKL-046-CONOSCENZA-SATURAZIONE-ACS-v1.json) collega i risultati a SATURATION_BLEND/1, /3 e /4. I [sorgenti di riproduzione](bkl046-acs-saturation-replay) includono codice, protocolli e rapporti, con FITS e riferimenti esterni fissati per impronta. Restano aperti la verifica indipendente su altre sorgenti, il recupero del nucleo e la validazione nativa ammessa. Nessun avvio PixInsight è attestato da questi controlli offline.
