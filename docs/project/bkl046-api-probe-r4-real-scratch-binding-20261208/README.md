# API-probe R4 · Identità del padre con un custode reale su NTFS

Il test usa entrambi i descrittori congelati della candidata Python R17, il custode R4 originale e il modulo Python di verifica del padre, tutti controllati tramite SHA-256. In un processo testimone si cambia soltanto la radice delle tre ricevute del modulo caricato in memoria. Sulla directory NTFS isolata il custode crea una prenotazione e registra il processo realmente avviato da Node. Il testimone usa le API Windows per leggere i propri PID e FILETIME.

Per ciascun descrittore si eseguono due casi indipendenti. Ogni caso rilegge due volte con successo active.json e le ricevute acquired e original, verificando nove campi di metadati per file. L'aumento di una unità del FILETIME viene respinto. Anche il solo cambiamento dell'ora di modifica della ricevuta original viene respinto a byte identici. Ripristinare i byte non ripristina la sessione e il successivo rifiuto avviene senza ulteriori letture dei record. Il processo testimone esce con codice 37 e la prenotazione del registro di prova resta trattenuta fino alla fine del caso.

Si tratta di un test della verifica di identità, con custode reale su un registro di prova. Restano da verificare prepare sull'intera catena, le revisioni indipendenti pertinenti e l'ammissione in produzione. Nessuna lettura del registro canonico, nessuna richiesta di ammissione canonica e nessun avvio PixInsight.

Riproduzione su DSG-Shared con `node collauda.cjs`. Servono i due descrittori della candidata, i file R4 statici e il runtime verificato indicati nel codice. I due lanci producono SHA-256 102344bab2e94627298e39cb643e85d1a73219b698e5a5e799e61cbc9c85e9ba per il JSON nella codifica UTF-8 prescritta dal comando PowerShell.
