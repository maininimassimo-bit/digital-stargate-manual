# BKL-046 · G191B2B dal preflight alla finestra testimone con la stessa prenotazione

Il preflight legge il soggetto di revisione congelato e verifica i file del renderer e l'eseguibile installato. Usa il medesimo custode R4, la stessa prenotazione e la stessa chiave pubblica dell'emittente che firma il ticket. Il custode esegue il proprio inventario processi. La configurazione di prova usa firme effimere e tempo di policy fissato. [Preflight precedente](../g191b2b-ingresso-custode-replica-20261203/README.md)

| Caso | Esito |
| --- | --- |
| Associazione valida | Un testimone WinForms avvia il ponte Node, consuma il ticket e deposita i quattro risultati numerici congelati. Lo stesso handle è usato per acquisizione, chiusura e osservazione dell'uscita a zero. La ricevuta del custode viene verificata e riletta. |
| Impronta di ammissione alterata | Il preflight rifiuta l'avvio del testimone e R4 conserva la prenotazione di prova. |
| Record originale assente | Il ticket è rifiutato, non sono inviate acquisizione o chiusura e la prenotazione resta trattenuta nella replica. |

Le due esecuzioni hanno prodotto byte identici per il rapporto. L'archivio numerico, la console, l'immagine del testimone e la ricevuta sono su H:. Il testimone usa dati numerici già calcolati, in una finestra di prova. Restano da qualificare la fiducia di produzione, l'ammissione canonica e l'esecuzione PixInsight.

Riproduzione. Dal pacchetto di revisione usare le cartelle replica e renderer, fixture/collaudo.json e review-subject.json. Genera.py combina replica/replay.py e la copia del verificatore di ingresso con custode in replica. Eseguire verifica.py con replica, nuova directory output, rapporto della fixture, coordinatore, Node, replica/consumer.cjs, directory del kit d'ingresso, renderer e soggetto di revisione. Nel kit salvare il verificatore d'ingresso come real-guardian-preflight.py e mantenere i cinque moduli già usati nel collaudo di ingresso.
