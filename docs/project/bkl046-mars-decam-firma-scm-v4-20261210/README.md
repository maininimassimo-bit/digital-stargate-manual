# BKL-046 MARS DECam · firma V4 e DPAPI sotto token SCM ristretto

Su DSG-Shared, un servizio temporaneo ha ripetuto il riscontro del canale con l'osservatore interattivo. Sotto il token ristretto effettivo in sessione 0, il servizio ha generato una chiave Ed25519 effimera, l'ha protetta con DPAPI CurrentUser e l'ha riaperta per firmare due mandati V4 di prova. Il materiale protetto è rimasto in memoria. Sono stati respinti un blob alterato, un'iscrizione estranea e la ripetizione del mandato.

Un processo distinto ha verificato entrambe le firme dalla sola chiave pubblica. Lo stesso controllo ha confermato il vincolo alla prenotazione e il limite di 20 secondi per l'avvio e 15 secondi per la chiusura. Il servizio temporaneo è stato rimosso e la rilettura di SCM l'ha confermato.

Le revisioni, i riscontri R4 e la finestra del caso di firma erano simulati. I pacchetti firmati allegati sono campioni pubblici di collaudo con chiavi effimere. Per la produzione restano l'installazione dell'identità permanente, la fiducia attestata, il collegamento ai riscontri effettivi e l'ammissione R4. Nessuna modifica al coordinatore canonico e nessun avvio di PixInsight.
