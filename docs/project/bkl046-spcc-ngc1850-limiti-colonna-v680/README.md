# BKL-046 · NGC 1850 · Riferimenti CRDS e righe assenti dal subarray

Il contesto HST CRDS hst_1377.pmap, tramite hst_wfc3_0667.imap e i tre selector UseAfter, associa alle date delle tre pose del 2010 lo stesso BIAC, la stessa PCTETAB e lo stesso dark corretto in caso di PCTECORR=PERFORM.

| Riferimento | File selezionato | UseAfter |
| --- | --- | --- |
| BIACFILE | zcv2057ni_bic.fits | 2009-05-10 00:00:00 |
| PCTETAB | 54l1347ei_cte.fits | 2009-05-10 00:00:00 |
| DRKCFILE | 5551543ci_dkc.fits | 2010-07-14 12:12:23 |

I tre RAW di archivio riportano PCTECORR=OMIT. Il riscontro applica offline la regola di rilevanza e la selezione temporale per l'ipotesi PERFORM. Non modifica gli originali e non implica che la pipeline supporti questo subarray.

## Righe mancanti nel controllo del 2015

Il controllo a piena colonna v679 è stato rieseguito e ha riprodotto esattamente il JSON già archiviato. Per le stesse 51 colonne di ICZA01BBQ il test conserva le righe a base zero 1027–2050 e sostituisce le rimanenti con livelli costanti di 0, 1, 12 o 25 e⁻. I pixel osservati dentro la finestra, gli altri parametri, le aperture e le maschere sono gli stessi del controllo.

| Sorgente | Correzione con colonna completa | Intervallo con riempimenti | Massimo scarto |
| --- | ---: | ---: | ---: |
| 4661271072268077952 | +2,0310% | +2,0304% – +2,0319% | 0,00089 punti percentuali |
| 4661271076597871488 | +5,0424% | +4,9464% – +5,0481% | 0,09594 punti percentuali |

Il limite vale per i quattro riempimenti e le due aperture valide della posa 2015. L'esposizione del 2015 usa post-flash e un parametro di rumore registrato nell'FLC, mentre il caso del 2010 richiede ancora una stima del livello elettronico e del parametro di rumore. Nessun RAW 2010 è stato corretto in questa prova.

## Riproduzione

Le regole CRDS, il dark corretto e i dati originali sono conservati su H. Lo script usa gli ingressi v679 e le due DLL con hash fissato. Passare la radice delle evidenze, la cartella v680, la cartella locale delle DLL e le dipendenze Python. Due esecuzioni hanno restituito il medesimo JSON. Nessun criterio scientifico chiuso.

[Contesto CRDS HST verificato](https://hst-crds.stsci.edu/browse/hst_1377.pmap) · [Controllo sul RAW 2015](../bkl046-spcc-ngc1850-controllo-cte-v679/)
