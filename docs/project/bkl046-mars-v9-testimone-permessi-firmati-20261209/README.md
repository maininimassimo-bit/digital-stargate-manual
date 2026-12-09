# BKL‑046 · Permessi firmati nel collaudo grafico MARS v9

Il replay esegue il modulo MARS di autorizzazione congelato con quattro chiavi Ed25519 effimere. Verifica le firme ARB e RQ, il legame con l'iscrizione e il grant di prova. Il firmatario e il verificatore controllano separatamente i permessi di avvio, chiusura e rilascio, legati alla prenotazione R4 della replica e al processo testimone.

Con i permessi integri, il test identifica e cattura la finestra reale, ne verifica la chiusura e l'uscita a zero e ottiene la ricevuta R4. Azzerando la firma del solo permesso finale, il verificatore restituisce `MARS_AUTH_SIGNATURE` e il guardiano conserva la prenotazione senza emettere una ricevuta. Le osservazioni astronomiche e il deposito delle chiavi sono di prova.

Le chiavi prodotte dal collaudo restano in memoria nel processo Node. Il risultato non attesta il servizio di firma di produzione né la prova nativa con PixInsight. Nessuna richiesta di ammissione canonica.
