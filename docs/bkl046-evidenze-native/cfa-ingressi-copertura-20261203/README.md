# BKL-046 · Ingressi CFA Drizzle per il confronto di copertura

Il pacchetto contiene 128 FITS, 192 sidecar XDRZ e due JSON di riferimento e inventario per RGGB, GRBG, GBRG e BGGR. Per ciascuno schema, 16 coppie di immagini CFA/RGB sono abbinate alle serie di spostamenti distinti, ripetuti e con pesi variabili. I valori R/G/B in FITS corrispondono ai segnali esatti del [riferimento di copertura](../cfa-riferimento-copertura-20261203/) divisi per 128.

Il generatore verifica immagini, Bayer, associazioni XDRZ, matrici, pesi e impronte rileggendo lo ZIP. Una seconda generazione riproduce lo ZIP byte per byte. Una lettura Astropy indipendente ha verificato tutti i 128 FITS, geometrie e parole chiave Bayer. Il pacchetto mantiene riferimenti relativi. Prima dello staging nativo servono la risoluzione dei percorsi con nuovo manifest, un controllo della direzione effettiva delle matrici e un controllo della scala dei pesi di PixInsight. Il caso con pixel omesso resta nel riferimento analitico e richiede una mappa di rifiuto separata.

Riproduzione con Python 3.12 in modalità isolata, passando al generatore una directory di uscita esistente e vuota e il file riscontro.json del riferimento di copertura. Nessuna richiesta di ammissione e nessuna esecuzione nativa.
