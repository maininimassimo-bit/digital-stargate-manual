# BKL-046 — Valutazione della ricevuta M20 dopo l'uscita in replica R4

Il collaudo aggiunge al banco R4 isolato la valutazione offline candidata di M20. Raccoglie i byte effettivi della continuazione, della dichiarazione, della ricevuta e della sua rilettura dalla pipe del testimone. Verifica gli schemi, le impronte e i legami con richiesta e prenotazione. Il processo Node che scambia i frame resta distinto dal padre Python associato al registro R4. Il banco originale osserva il canale del testimone e attende l'uscita del padre, poi verifica l'eventuale ricevuta di rilascio del registro di replica.

| Caso | Esito del valutatore offline |
| --- | --- |
| Rilettura verificata, uscita zero e rilascio della replica | NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW |
| Rilettura verificata, uscita 17 e prenotazione trattenuta nella replica | INCONCLUSIVE_NATIVE_CUSTODY_INCOMPLETE |
| Nove esiti senza attestazione del lettore | INCONCLUSIVE_NO_NATIVE_RECEIPT |

La stessa ricevuta, con esito alterato dopo la rilettura, viene respinta. Vengono respinte anche l'attribuzione a una prenotazione estranea e la sostituzione del tempo di creazione del processo. Il rapporto conserva l'esito originale di ciascun test separatamente dal verdetto prudenziale del valutatore. Gli identificativi effimeri dei processi e delle prenotazioni restano nei processi della replica.

La replica usa processi, pipe e record di uscita effettivi, con inventario, metadati scientifici e diagnosi MARS simulati. Il registro canonico è osservato in sola lettura. Nessuna ammissione canonica, nessun avvio PixInsight e nessuna chiusura scientifica. L'esito nominale è un esito della fixture.

Per riprodurre da DSG-Shared, eseguire riproduci.ps1 con un percorso assoluto nuovo in locale come parametro ReplicaPath. Lo script prepara una copia dal manifest vincolato, rilegge gli ingressi FITS congelati dalla cartella r2 e usa lo ZIP del lettore XISF su H: con l'impronta fissata dal banco originale. L'originale e il valutatore candidato vengono verificati per SHA-256. [Valutatore candidato](../bkl046-mars-orion-m20-candidate-review-rules-20261207/valuta.py)


Due esecuzioni hanno prodotto gli stessi byte. Negli undici casi, tutti i campi del rapporto originale sono rimasti identici dopo l'aggiunta della valutazione offline.
