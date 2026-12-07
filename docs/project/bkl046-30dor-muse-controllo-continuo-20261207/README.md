# BKL-046 — Controlli del continuo MUSE nelle due nuove aperture

La prova ripete integralmente il rapporto precedente e conserva tutti i campioni spaziali appaiati di A818 e A785. Si verifica il contrasto Hα con fondo spettrale costante, affine e quadratico, anche nel solo nucleo e rimuovendo a turno ciascun canale della riga. Due fit affini aggiuntivi usano alternativamente metà dei canali laterali. I canali laterali tenuti fuori dal fit sono usati come controllo, normalizzando per il numero di canali.

| Apertura | Contrasti Hα positivi | Massima variazione del contrasto integrato rispetto al fit affine | Massimo rapporto assoluto fuori riga / Hα per canale |
| --- | ---: | ---: | ---: |
| 3″ | 280/280 | 0,63% | 0,18% |
| 5″ | 280/280 | 0,33% | 0,30% |

I conteggi includono entrambe le pose, le due selezioni spaziali precedenti, entrambi gli stimatori dell'anello e le diverse finestre spettrali. Riutilizzano gli stessi campioni. I controlli fuori riga hanno anche valori non nulli e possono contenere struttura astronomica o residui di riduzione. Per queste aperture, lo scarto fra i segni MUSE e DeMCELS T08 persiste agli interventi sulla stima del continuo MUSE. La calibrazione fra strumenti, la PSF del prodotto sottratto e la verifica nativa restano aperte.

Due esecuzioni hanno prodotto lo stesso JSON. Il programma richiede le directory dei pacchetti Astropy/NumPy e SciPy, la radice dell'archivio coordinatore e un nuovo percorso di uscita.