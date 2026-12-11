# R4 · Baseline e inventario per l’installazione su DSG‑Shared

La doppia lettura ha verificato le identità fisiche della directory di stato, del lock e dell’archivio. Ha conservato quattro file canonici con le impronte già note. Nel pacchetto di codice e nel manifesto candidato ci sono 15 file da aggiungere e tre da sostituire. `CURRENT.json` richiede una sostituzione separata con il documento definitivo. `RegistryIdentity` è assente nella vista Windows a 64 bit. Al rilevamento era assente anche `active.json`.

La copia dei quattro file serve a verificare la provenienza e a preparare un eventuale ripristino. La lettura non ha preso il lock R4. Al momento del passaggio vanno ricontrollate impronte e identità sotto blocco esclusivo, con i pacchetti e le firme definitivi. L’assenza del record attivo osservata qui non autorizza quel passaggio.
