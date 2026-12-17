# BKL-046 — Pacchetti ripristinabili delle maschere sperimentali

I due ZIP conservano le differenze binarie delle maschere sperimentali, il protocollo, il codice e i risultati di NGC 2808 e Omega Centauri. I pacchetti appartengono alle prove documentate ai commit d3004d87c672fdbfd237fb3a89b34be0fb9f913e e a3ddaf808774b0e7d0dced38fd6ca84baa0a4316.

Per ogni differenza binaria si usano bit da sinistra verso destra all'interno del byte, in ordine di riga. Le dimensioni sono indicate nel report. Un bit a uno indica la riammissione in una delle maschere sperimentali. Il bit può essere applicato in OR alla maschera DQ256 ricalcolata identificata dal rapporto precedente.

Il recupero di questi due ZIP riguarda gli artefatti prodotti dallo studio. Le pose FITS e le maschere DQ256 di partenza restano dipendenze identificate nei rapporti precedenti. Il corpus storico misto resta soggetto alla decisione dell'Owner sulla destinazione e sul perimetro autorizzato, prevista dal criterio OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_06.
