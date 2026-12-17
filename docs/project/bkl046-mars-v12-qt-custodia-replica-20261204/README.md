# BKL-046 · Chiusura del testimone Qt e rilettura NTFS

Due esecuzioni indipendenti in sessione 2 su DSG-Shared hanno avviato un testimone Qt. In ciascuna, il runner ha scritto e riletto il tentativo prima della chiusura, il supervisore ha verificato la finestra e osservato una singola chiusura ordinaria con uscita 0 attraverso lo stesso handle. Il runner ha rifiutato un secondo invio. [Esecuzione con tentativo persistente](../bkl046-mars-v12-tentativo-durabile-replica-20261204/README.md)

Una prima esecuzione era stata respinta prima della chiusura perché la lettura PowerShell dell'impronta era incompatibile con l'handle ancora aperto dal runner. I due collaudi successivi usano un handle di sola lettura il cui modo di condivisione consente all'handle esistente di restare aperto.

Un processo Python separato ha riletto tre ricevute per prova, verificato otto identità NTFS distinte contando le due directory e associato PID, ora di creazione e HWND nei tre record. Ha respinto lo scambio delle ricevute di uscita, l'alterazione del tentativo e lo scambio dei record del supervisore. Lo ZIP locale su H: con i sei originali e i due rapporti è stato riletto byte per byte. SHA-256 dello ZIP 858ea9064cb2d8a0f83088ece6407059d799a464ddcda32a15bfabced02bac7c.

Il collaudo usa testimoni e mandati di replica. Il controllo finale ha ritrovato la prenotazione canonica trattenuta e l'istanza PixInsight originale. L'applicazione della procedura sul registro di produzione resta soggetta ai mandati di produzione e al coordinatore R4.
