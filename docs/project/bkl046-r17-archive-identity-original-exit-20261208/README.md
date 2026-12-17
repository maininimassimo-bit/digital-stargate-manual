# BKL-046 · Identità dell’archivio e uscita del processo originale

Candidata per rispondere ai rilievi ARB sul soggetto deebaba0a20ebe31720c70955a1f2a6b884dc9292a1b75522fbbb1839242ac06. Il soggetto precedente resta immutato.

- Il custode controlla l’handle originale del padre e revoca il job se il padre esce con errore o lascia processi attivi. Quattro casi reali in replica coprono padre con uscita zero o 17 e job popolato o vuoto. L’uscita zero con job vuoto permette i successivi controlli di rilascio.
- Il produttore memorizza l’identità NTFS di ogni membro dall’handle di creazione esclusiva. La conserva attraverso pubblicazione e prova di rilascio. Dodici casi su NTFS coprono il percorso ordinario, interruzioni, sostituzione a byte invariati in tre momenti e aggiunta di un hard link.
- La prova d’archivio compare in result.archiveProof solo nella risposta exit del processo originale. Il collaudo usa il canale Node e il parser passivo installati, con Python separato in replica. Il fixture Python verifica anche rifiuto di uscita prematura, richiesta alterata, mutazione e fallimento di chiusura.
- La replica indipendente del bootstrap precedente ha preparato 78 file, avviato soltanto un testimone mediante START, verificato il permesso e l’handle, osservato l’uscita zero e conservato la prenotazione isolata.

I risultati qualificano i casi indicati. Resta aperto il rilievo ARB sul confine fra controllo della scadenza e chiamata Windows di disposition. Serve inoltre ricomporre i moduli nel descrittore e ripetere la revisione del pacchetto completo. Nessun accesso al registro canonico, nessuna ammissione nativa e nessun avvio PixInsight.

Riproduzione su DSG-Shared con Python isolato, Node, O:\dsg-shared-runtime-v3 e i sorgenti del parser passivo installati. Passare ai tre script Python un percorso JSON di output assente. Passare a collauda-canale.cjs il percorso dell’eseguibile Python e un percorso JSON assente.