# BKL-046 · Accettazione Orion nel produttore DECam v347

Il padre prepara il consenso per M20 quando la sequenza, dopo avere verificato Orion, chiede il secondo campo. Il consenso porta la SHA-256 della prima risposta autenticata, il descrittore, la prenotazione, la sessione, la richiesta e il nonce. Il produttore candidato richiede il pacchetto esatto e la verifica dell'autorità prima di invocare M20.

Undici scenari esercitano il produttore PJSR con API simulate. Dieci scenari esercitano il padre e la mailbox su NTFS, inclusa la mancata pubblicazione del consenso. Entrambe le repliche producono riscontri identici. Nessuna richiesta M20 parte quando il consenso è assente o la risposta Orion è invalida.

Restano da collegare e qualificare il canale di attestazione del processo PixInsight effettivo e le chiamate native. Le prove simulano l'autorità. Nessuna ammissione canonica e nessuna chiusura scientifica.
