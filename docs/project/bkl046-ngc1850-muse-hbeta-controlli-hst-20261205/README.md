# NGC 1850, cubi MUSE nella banda H-beta per 617 e i controlli HST

I ritagli pubblici ESO SODA contengono i piani DATA e STAT e coprono 4825–4905 Angstrom intorno al campo HST. Il roster fissa 617 e tutti i nove controlli con contrasto HST F487N misurabile a 5 pixel. Nei tre FITS l'asse AWAV e in aria. Sono disponibili 10 campioni nella finestra centrale H-beta, 27 nella finestra che include le ali, e 9 in ciascuna delle due finestre laterali. La disponibilita spettrale e stata verificata sulle intestazioni FITS, mentre la copertura per la singola stella richiede registrazione e validazione della PSF. [SODA nell'archivio ESO](https://www.eso.org/cms/eso-data/programmatic-access.html)

Il primo prodotto trovato e un combinato con NCOMBINE=76. Il suo MJD finale coincide con quello della visita MUSE del 6 febbraio 2021 e quindi i loro intervalli si sovrappongono. La composizione grezza del combinato resta da riscontrare. Una terza acquisizione, 15 gennaio 2019, fornisce una coppia di visite temporalmente disgiunte con il 6 febbraio 2021. Le singole visite hanno entrambe NCOMBINE=5.

I tre FITS originali sono archiviati su H, per circa 106 MiB complessivi, con URL nei manifest. Due verifiche indipendenti degli stessi byte hanno prodotto lo stesso rapporto, SHA-256 8aa83a6b340c1a914ae7551794b9c642787af6cb85ac27a4726569ba3344daa7. Il rapporto riguarda gli ingressi. Restano da misurare i profili stellari e l'effetto di contaminazione vicino a 617, tenendo separate le epoche HST e MUSE.

    python -B verifica.py DIRECTORY_FITS_E_MANIFEST nuovo-riscontro.json
