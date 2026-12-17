# BKL-046 · Aggiornamento del file di conoscenza per 30 Doradus

La [verifica di custodia](riscontro.json) lega 33 file identici tra H fisico e una revisione immutabile della PR. Questo aggiornamento integra [il dossier sul fondo diffuso](../30dor-conoscenza-fondo-20261203/README.md), mantenendo aperti i tre assi e i criteri originari.

| Asse | Evidenza acquisita | Requisito residuo |
| --- | --- | --- |
| DIFFUSE_BACKGROUND/1 | A 2,5″ di sfocatura nominale una sola apertura supera la soglia su coppie fisse. Tutte le 16 coppie valide danno contrasto negativo per HST e positivo per le due tessere DeMCELS. Le pose appartengono allo stesso programma 11360. [Coppie fisse](../30dor-coppie-hst-fisse-20261203/README.md) | Copertura sufficiente in più aperture e replica indipendente. |
| DIFFUSE_BACKGROUND/2 | Nei ritagli DeMCELS non sono disponibili mappe PSF. Nessuno dei nuclei stellari N662 selezionati supera il criterio nel prodotto con continuo sottratto. [PSF nei prodotti finali](../30dor-psf-continuo-sottratto-20261203/README.md) · [Metadati](../30dor-demcels-metadati-psf-20261203/README.md) | PSF misurata e kernel validato. Restano aperti CFA, Variable15, trasformazioni non identità e rumore nei domini previsti. |
| DIFFUSE_BACKGROUND/3 | Nelle finestre laterali MUSE l’RMS normalizzato è 1,26–2,79. Nei fit correlati il contributo differenziale [N II] resta positivo. A passabande fissate il limite superiore condizionato e linearizzato alla deviazione standard è al massimo 0,081 punti percentuali. [Rumore](../30dor-muse-rumore-empirico-20261203/README.md) · [Propagazione](../30dor-muse-passabande-incertezza-20261203/README.md) | Modello d’errore che comprenda PSF e scala fotometrica. Serve una replica nativa ammessa. |

Le misure sono locali e non attestano una chiusura scientifica, un confronto fotometrico assoluto o un’esecuzione PixInsight.
