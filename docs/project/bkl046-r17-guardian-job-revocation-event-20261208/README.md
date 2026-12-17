# BKL-046 · Evento di revoca del custode R4

Il custode crea un evento Windows privato a reset manuale e trasferisce al padre un handle con solo SYNCHRONIZE. Il mittente Node e il padre confrontano su FD5 la stessa impronta del pacchetto completo del job V2. Il padre rifiuta l'alias fra handle e osserva sia l'evento sia la presenza del custode. Scadenza o regressione dell'orologio inducono il custode a segnalare l'evento prima di chiudere il job.

In sette casi su DSG-Shared, le revoche del job prima e dopo la ripresa sono osservate attraverso l'evento e l'uscita è osservata dall'handle del testimone originale. Entrambe riportano zero, senza effetto del testimone e senza RELEASE. L'alias tra handle del job ed evento impedisce la conferma FD5. Il tentativo di segnalare l'evento dal padre è respinto con accesso negato. Nei casi di scadenza durante il commit, il custode mantiene il record attivo, con la ricevuta presente soltanto se scritta prima della scadenza. Il caso integro è rilasciato.

La prova usa veri eventi, processi e Job Object, il piano proposto e un registro R4 isolato. L'avanzamento del contatore è iniettato per riprodurre le scadenze. Il padre è un testimone della catena di rilascio, con le fasi native precedenti modellate. In caso di uscita improvvisa del custode l'evento può restare non segnalato. Il controllo separato della sua identità e presenza resta quindi obbligatorio. Il collegamento alla factory di produzione e le condizioni di isolamento del piano restano da qualificare. Nessun accesso al registro canonico e nessun avvio PixInsight.

Riproduzione su DSG-Shared, da copia estratta, con Node del runtime Codex:

    node banco.cjs replica.json O:\dsg-shared-runtime-v3