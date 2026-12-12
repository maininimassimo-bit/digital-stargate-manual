# BKL-046 · Comparatore degli esporti CFA Drizzle

Il comparatore controlla 20 coppie di FITS lineari RGB e pesi, per quattro schemi Bayer e cinque condizioni ciascuno. Confronta la copertura e i valori di tutte le 64 celle interne per canale contro il [riferimento congelato](../cfa-riferimento-copertura-20261203/). Registra le impronte di entrambi gli esporti e distingue una forma relativa compatibile da una corrispondenza assoluta dei pesi. Una riscalatura uniforme può conservare la prima ma fa fallire la seconda.

Il collaudo con FITS simulati accetta le 20 coppie esatte. Rileva distintamente una riscalatura, una perdita di copertura e una variazione d'intensità. Il verificatore usa coordinate FITS esplicite, senza stimare traslazioni o riflessioni sui risultati. La qualifica della convenzione geometrica e l'autenticazione degli esporti restano responsabilità della prova nativa.

Il comando accetta directory del runtime Astropy/NumPy, percorso dello script verifica.py di riferimento e percorso nuovo del rapporto. Senza argomenti ulteriori esegue il collaudo simulato. Con --products legge le coppie rgb.fits e weights.fits nelle sottodirectory schema/condizione, con condizioni distinct, repeated, weighted, matching e nonmatching. Nessuna prova nativa eseguita.
