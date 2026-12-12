# BKL-046 — Qualifica della directory di uscita prima di Demand

Il carico v420 apre bootstrap-output prima di inizializzarsi. La verifica del solo contenuto dello ZIP v428 respingeva quella directory, benché necessaria al servizio. v431 la richiede vuota prima dell'abilitazione. File e directory del runtime devono consentire al servizio la sola lettura. Solo bootstrap-output concede al SID del servizio la scrittura, con proprietario Administrators e DACL protetta.

Sul pacchetto completo v427 si sono verificati 804 file NTFS e 866 descrittori simulati. La rilettura ha dato lo stesso esito prima e dopo le due rinomine v430. La replica della sonda è stata preservata. Sette difformità sono state respinte, tra cui un residuo di un tentativo precedente, la scrittura sul runtime e la proprietà della cartella assegnata al servizio.

Il lettore dei descrittori reali deve operare nel contesto amministrativo protetto. L'abilitazione e l'uscita del servizio Windows restano da qualificare. Nessuna modifica al servizio reale o al registro R4. Nessuna ammissione PixInsight.
