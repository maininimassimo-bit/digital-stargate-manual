# BKL-046 — Verifica annidata di un modello quadratico per i residui ZTF

Il bersaglio è la differenza di magnitudine Zubercal meno ZTF con colore PS1 applicato al catalogo originale. Il banco riusa lo stesso campione e le stesse ripartizioni del confronto lineare. Riproduce il P90 delle tre alternative precedenti entro 10⁻⁸ mmag prima di introdurre il modello quadratico.

Il nuovo modello aggiunge X², XY e Y² ai termini lineari e impiega un termine ridge fissato a 0,02 per riga di stima, con regressori standardizzati e intercetta libera. Per ciascuna ripartizione esterna si seleziona un modello usando soltanto il P90 medio delle ripartizioni interne fra le tre notti di stima. Quando un settore è escluso, rimane fuori anche dalla selezione interna. Tutti i modelli sono valutati sulla forma centrata del residuo e non sullo zero point assoluto.

| Campo | Esclusione | Ripartizioni | Costante, mmag | Quadratico fisso, mmag | Modello scelto all'interno, mmag |
| --- | --- | ---: | ---: | ---: | ---: |
| Orion | Notte | 4 | 17,60 | 21,12 | 17,60 |
| Orion | Notte e settore | 32 | 16,20 | 18,92 | 16,20 |
| M20 | Notte | 4 | 16,95 | 17,32 | 18,06 |
| M20 | Notte e settore | 64 | 17,45 | 19,11 | 18,70 |

Il P90 mediano del quadratico fisso supera quello costante in tutte le configurazioni. Nella verifica notte e settore, la procedura di scelta interna supera il riferimento costante in una ripartizione su 32 in Orion e in cinque su 64 in M20. I rapporti conservano tutti gli esiti e la selezione in ogni ripartizione. Le ripartizioni riusano le stesse pose; il risultato riguarda la superficie provata e le stelle ammesse. Rimangono aperte la ricostruzione della risposta del sensore e la prova nativa.

Per riprodurre da DSG-Shared, eseguire misura.py con il percorso di uscita. Il programma rilegge gli ingressi già congelati sul volume O: e le sorgenti scientifiche vincolate su H:. Due esecuzioni hanno prodotto gli stessi byte. [Rapporto delle ripartizioni lineari](../bkl046-ztf-zubercal-held-out-spatial-color-20261207/riscontro.json)
