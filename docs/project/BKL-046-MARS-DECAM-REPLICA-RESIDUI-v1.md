# BKL-046 · MARS · Replica spaziale dei residui DECam

Per ciascun campo sono state confrontate due coppie disgiunte di pose DECam della stessa banda, con tutte e quattro le immagini riscalate allo stesso MAGZERO. Si usano solo le posizioni sulla griglia TAN con DQ=0 e quattro pixel SCI finiti in ogni posa. I residui sono seconda meno prima posa all'interno di ciascuna coppia. Si confrontano le mediane degli stessi riquadri e si valuta la predizione del residuo recente usando il residuo della coppia più vecchia, con esclusione del riquadro di verifica e dei suoi vicini durante la stima.

| Campo | Punti comuni a quattro pose | Dopo esclusione Gaia di 6″ | Correlazione di rango senza / con maschera | Variazione dell'RMSE rispetto alla sola costante, senza / con maschera |
| --- | ---: | ---: | ---: | ---: |
| Orion | 39.949 | 38.697 | 0,606 / 0,604 | −18,6% / −18,3% |
| M20 | 41.680 | 23.373 | 0,182 / 0,220 | +3,8% / +3,0% |

Il confronto ha 61 riquadri valutabili in Orion e 62 in M20. In Orion una parte della struttura residua è prevedibile da una coppia distinta. In M20, col metodo fissato, il trasferimento peggiora la previsione rispetto alla costante. I riquadri condividono cielo e strumento. La prova non separa in modo causale il cielo, la calibrazione e gli effetti del rivelatore. Non qualifica il flusso assoluto o la risposta nativa di MGC.

Dati Gaia DR3, ESA/Gaia/DPAC, via Gaia@AIP e ARI. Immagini NSF NOIRLab Astro Data Archive. Nessun avvio PixInsight e nessuna chiusura scientifica.

Il ricalcolo ha riprodotto il rapporto byte per byte.

SHA-256 archivio H d228a62fa057d50ace65d52843c51ec39e156f74066fe827484514aa22b5644e.
SHA-256 riscontro 6ec527bcf1c90a8954df5d070ba4e7b8a71fbeec1e8b1380a14c4c376607f58c.
