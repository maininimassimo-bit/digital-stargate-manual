# BKL-046 MARS v12 — Custodia del testimone di uscita

Il lettore Windows mantiene aperte la directory di custodia e le due ricevute. Verifica gli identificativi NTFS, le lunghezze e le impronte prima di consegnare i byte già letti al chiamante. Il chiamante può mantenere gli handle fino alla fine della transizione.

Due esecuzioni su DSG-Shared hanno accettato la rilettura degli stessi oggetti e respinto sette casi. Sono inclusi la scrittura durante la lettura, la rinomina del file, l'apertura della directory con diritto di cancellazione, la sostituzione con byte identici, l'alterazione sullo stesso oggetto, il collegamento fisico aggiuntivo e una directory diversa.

Il test iniziale ha mostrato che aprire la directory con i soli attributi permetteva a un secondo handle di richiedere DELETE. La versione collaudata apre la directory in lettura effettiva e respinge quel secondo handle con errore di condivisione.

La custodia protegge l'identità e i byte durante la transizione. L'identità autorizzata dell'emettitore e il percorso di produzione richiedono ancora qualifica. I due pacchetti di recupero installati riguardano prenotazioni precedenti e DSGMarsPjsrIssuer risulta fermo. Nessun input PixInsight o scrittura nel registro canonico.
