# Digital StarGate · Conoscenza BKL-046 e BKL-051 v18

L'incremento verifica 71 file in 18 commit della PR #659. Per 69 file il Git blob coincide con quello della copia originaria su H o K. Due README sono versioni editoriali GitHub e sono stati acquisiti e riposti su H con la relativa impronta. Per il documento sulla copertura spettrale è conservata separatamente anche la versione pubblica precedente. Due verifiche hanno prodotto lo stesso indice.

| Area | Riscontro riconciliato | Verifica ancora richiesta |
| --- | --- | --- |
| NGC 1850, contributi stellari | Il 18 dicembre lo scarto F673N/F656N relativo ai controlli è maggiore per la 61 che per la 617 nei cinque modelli, anche escludendo a turno una stella di controllo. Con tutti i controlli disponibili la coppia supera tutte le coppie di controllo in un solo modello su cinque. | Spettri indipendenti di entrambe le stelle. |
| NGC 1850, copertura indipendente | MAST non dà copertura fra le 127 impronte restituite dalla ricerca con limite sui centri. ESO restituisce gli stessi 20 prodotti MUSE per entrambe. Il campo 1 WiFeS, sulla figura pubblicata, include marginalmente la 617 mentre la 61 cade oltre il bordo. | Cubi originali e WCS per ciascuna esposizione, oppure altra osservazione indipendente. |
| Drizzle e Orion F658N | Sono riconciliati i controlli offline che legano traslazione XDRZ, campionamento, acquisizione del testimone e uscita dello stesso processo. | Esecuzione ammessa da R4 con la finestra originale di PixInsight e verifica scientifica. |
| BKL-051 F06 | Il preflight archiviato verifica 158 file e la visibilità della sessione 0 dal launcher. L'inventario rileva un'istanza PixInsight già attiva. | Fiducia di produzione, acquisizioni reali controllate di camera e monitor, inventario PixInsight libero e ammissione canonica. |

Il registro R4 risulta ancora trattenuto per MARS v12. Alla verifica il servizio emittente è fermo e l'istanza PixInsight della prenotazione è ancora presente nella sessione interattiva. Il rilascio e l'ammissione richiedono riscontri distinti. L'aggiornamento documentale dichiara zero nuovi avvii di PixInsight e zero chiusure scientifiche.

- [Conoscenza v17](../DSG-conoscenza-BKL046-BKL051-v17-20261204/README.md)
- [Contributi stellari MUSE](../../project/bkl046-ngc1850-muse-contributi-stelle-20261204/README.md)
- [Impronte spettrali nei cataloghi ESO e MAST](../../project/bkl046-ngc1850-archivi-impronta-coppia-20261204/README.md)
- [Campi WiFeS per la coppia](../../project/bkl046-ngc1850-wifes-copertura-coppia-20261204/README.md)
- [Candidata Orion F658N](../../project/bkl046-orion-f658n-ticket-candidata-r4-20261204/README.md)
- [Preflight installato F06](../../project/bkl051-f06-preflight-installato-dsg-shared-20261204/README.md)
