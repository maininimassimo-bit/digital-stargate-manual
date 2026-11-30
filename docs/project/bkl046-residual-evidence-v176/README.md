# BKL-046 · Trasporto FD3 per il descrittore Drizzle centrato

Il collaudo usa l'adattatore originale R4 e il codice del coordinatore installato. Nella copia di test cambia solo l'ingresso dell'adattatore, che punta a un registro temporaneo su O. Un padre Python reale invia PID e FILETIME su FD3. Il raccoglitore verifica in Windows identità, parentela e ricevute. Il padre riapre il registro isolato, verifica di nuovo i record e controlla il digest del descrittore prima di scrivere la propria attestazione.

Il percorso valido ha verificato il descrittore e rilasciato la prenotazione dopo l'uscita a zero. Operazione difforme, impronta della ricevuta difforme e descrittore difforme sono stati respinti con uscita 3. I tre rifiuti hanno conservato prenotazione e ricevute originali. Anche un rilascio anticipato è stato rifiutato in ogni scenario.

Il descrittore fissa build, ingressi, sequenza e cattura del test centrato. Questa versione qualifica il passaggio di identità e descrittore verso il padre usando un testimone. Per una prova scientifica resta da integrare la sessione PJSR e rivedere il fascicolo eseguibile con le sue impronte definitive. Nessuna richiesta di ammissione, nessuna scrittura nel registro canonico e nessun avvio di PixInsight.
