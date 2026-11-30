# BKL-046 · Coppie stellari osservate in IC 1805

Questo confronto estende le [sovrapposizioni sintetiche di profili IGAPS](README.md). Nel test sintetico entro 3 pixel il vantaggio dell'ellitticità cambia segno escludendo a turno una delle quattro visite. A 8 pixel il modello ellittico guadagna 1,91 punti percentuali congiuntamente su flusso e colore. Il vantaggio resta positivo escludendo ciascuna visita. I casi ripetono le stesse stelle e non sono campioni indipendenti.

## Confronto sulle pose osservate

La selezione astrometrica fissata su Gaia DR3 ha trovato cinque coppie coperte in r e Hα nelle pose IGAPS, con separazioni da 3,45 a 6,65 pixel. Manca un caso osservato entro 3 pixel. Ogni coppia ha spettro XP per una sola componente. I flag astrometrici e i conteggi dei transiti confusi sono conservati nel riscontro. [Gaia@AIP](https://gaia.aip.de/tap/)

Pan-STARRS mostra due picchi locali in quattro coppie. Nelle maschere integrali tutti gli otto nuclei sono privi di flag entro tre pixel. Nei ritagli esaminati i valori NaN della maschera corrispondono a zeri nell'originale. I tre profili PSF producono rapporti IGAPS r dal 7,2% al 31,6% inferiori ai corrispondenti rapporti Pan-STARRS. I due sistemi di banda sono diversi e non è stata qualificata la covarianza dei pixel ricampionati. [Maschere Pan-STARRS](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812349/PS1%2BMask%2BImage)

Tre esposizioni CFH12K in Hα da 1.875 s coprono due coppie. Per la coppia 2, il rapporto cambia del 36% circa tra le due pose con pixel sopra la soglia conservativa. Nella terza posa nessun profilo restituisce due flussi positivi. Per la coppia 3, l'unica posa con fit positivo dà un rapporto seconda/prima da 47 a 258 a seconda della PSF. Nella tabella fotometrica CFHT nessuna delle coppie ha entrambe le componenti misurate in Hα. Queste pose non forniscono un riferimento Hα ripetibile. [Sung et al.](https://doi.org/10.3847/1538-4365/aa6d76)

## Sensibilità al riferimento Pan-STARRS

La fotometria PSF di catalogo in r è disponibile per entrambe le componenti di due coppie. Usando quel riferimento, IGAPS restituisce rapporti inferiori dello 0,7–5,9% per la coppia 2 e dell'1,2–9,9% per la coppia 3. Il confronto più ampio sopra usa il fit sui ritagli. Entrambi i riferimenti appartengono a Pan-STARRS e condividono la stessa risposta di banda. Il confronto dipende dal metodo di misura, oltre che dai possibili effetti del filtro e della PSF. [Fotometria Pan-STARRS](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812410/PS1%2BMeanObject%2Btable%2Bfields) · [Evidenza nel file di conoscenza](conoscenza-confronto-fotometrico-v1.json)

## Impedimenti alla validazione

Restano da qualificare la PSF locale, il trasferimento fra le bande r, la covarianza e un riferimento Hα separabile. Il risultato indica i limiti dei campioni osservati. La prova PixInsight richiede un piano revisionato e l'ammissione del coordinatore comune. Nessun avvio PixInsight e nessuna chiusura scientifica.

| Evidenza in archivio | SHA-256 |
| --- | --- |
| Sensibilità tra visite sui casi sintetici | `4bf0d04ba368ecd6916869fdb6491325ecc522f591baa42c452dd38a2deaf5fe` |
| Selezione delle coppie osservate | `fe9a230143534fe3d0ae95510856c76bb8923c189a4ae8784f76cada072935d5` |
| Verifica degli spettri Gaia | `ab6d9d3bd0b811ed077c2ddf7a92c4079f0193a32b6d391f5fb5fb935cabe8b5` |
| Maschere Pan-STARRS | `87dcc4f5195383b36c897d50e757d96da5ac4e2c5e1d8b8289fa115c5ab48e92` |
| Confronto fotometrico IGAPS–Pan-STARRS | `4d2f1d2ba2a013de012c1072af9d4dec42450f8a0a8ce58ff03acdf1f2ca390d` |
| Tre esposizioni CFHT Hα | `9c70366fe68a4c5ed2fb937e79626fa98b02a4238844e7b24c4df551254c7c42` |
