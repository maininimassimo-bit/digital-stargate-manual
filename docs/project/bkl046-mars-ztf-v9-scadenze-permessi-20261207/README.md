# BKL-046 MARS/ZTF v9 — scadenze dei permessi

Il permesso START_NATIVE ha una validità breve fino al suo consumo. Dopo il consumo, la durata del tentativo resta vincolata all'iscrizione di deployment, al grant e alla prenotazione R4 viva. CLOSE_NATURAL richiede un permesso distinto e ancora valido al momento del consumo. Il termine breve dell'avvio non viene riutilizzato per la decisione di chiusura.

Con orologio di prova, un tentativo lungo 35 secondi ha ottenuto e consumato il permesso di chiusura dopo la scadenza del permesso di avvio già consumato. I controlli hanno respinto il consumo tardivo sia per l'avvio sia per la chiusura. Sono stati respinti anche l'iscrizione scaduta e la sostituzione del record R4 durante il tentativo. Il collaudo integrato è stato ripetuto con la stessa modifica e con named pipe reale e DPAPI CurrentUser.

Le prove usano chiavi effimere. Nessun servizio di produzione avviato, nessuna ammissione canonica e nessun avvio PixInsight.
