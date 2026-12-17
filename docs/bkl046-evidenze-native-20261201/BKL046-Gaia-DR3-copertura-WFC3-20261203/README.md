# BKL-046 · Riscontri fotometrici indipendenti per le sorgenti Gaia XP

Per 33 sorgenti con campioni negativi nel riscontro storico sono state eseguite 33 ricerche MAST con raggio di 0,05 gradi, collezione HST e strumento WFC3/UVIS. Il servizio ha restituito un solo risultato, in F469N. Nessuna immagine F390M o F390W compare nelle risposte. Questo è un riscontro di disponibilità entro i parametri dichiarati. Non sono state scaricate immagini HST.

Il crossmatch Gaia DR3 con SDSS DR13 ha restituito 33 identificativi, tutti ritrovati nella tabella fotometrica SDSS DR18. Con selezione su associazione, primarietà, tipo stellare, fotometria pulita, flag di banda e incertezza PSF non superiore a 0,05 mag, 22 sorgenti sono utilizzabili per g−r. La differenza mediana assoluta fra g−r sintetico e osservato è 0,0694 mag, senza riadattamento dello zero. La mediana dell'errore fotometrico combinato in quadratura è 0,0300 mag. L'azzeramento dei campioni negativi cambia g−r al massimo di 0,00052 mag. Questo confronto non discrimina l'azzeramento in g−r.

La griglia XP copre solo l'81,04% del peso della passband u SDSS usata qui per una sorgente AB piatta. Non si confronta il colore u−g sintetico troncato con la fotometria u−g integrale. Restano da verificare la copertura UV, le differenze di calibrazione e un confronto con immagini nelle bande sensibili. Nessuna nuova invocazione PixInsight.

Il calcolo da Gaia usa gli spettri con segno e le curve di sistema per sorgenti puntiformi. Gli ingressi fotometrici e le curve sono conservati su H: con query e risposte. Il codice pubblicato rigenera il riscontro MAST in modalità replay e il confronto SDSS senza rete. Nessuna chiusura scientifica.

Fonti [ricerca MAST](https://mast.stsci.edu/api/v0/_services.html) · [crossmatch Gaia–SDSS](https://gea.esac.esa.int/archive/documentation/GEDR3/Catalogue_consolidation/chap_crossmatch/sec_crossmatch_externalCat/ssec_crossmatch_sdss.html) · [fotometria e flag SDSS](https://sdss.org/dr18/tutorials/using_bitmasks/) · [curve SDSS](https://www.sdss2.org/dr7/instruments/imager/index.php). Dati Gaia ESA, elaborati da DPAC.
