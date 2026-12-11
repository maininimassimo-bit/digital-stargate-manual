# BKL-046 — Scadenza dell'avvio SCM e della sessione operativa

Il verificatore conserva il limite di 60 secondi del mandato per il dispatch SCM. Il dispatcher usa per la sessione operativa il primo termine tra la scadenza dell'autorità firmata e la scadenza del budget nativo, calcolata dalla creazione del processo originale osservata da R4. Il budget di 1.200 secondi è quello già vincolato dal soggetto scientifico. Un pacchetto può avviare il servizio solo entro la finestra del mandato. La chiusura resta vincolata al processo originale e alla durata dell'autorità operativa.

I test verificano il rifiuto del mandato scaduto, futuro o firmato con una durata eccessiva. Il broker rifiuta la seconda azione alla scadenza operativa. La prova in replica con pipe Win32 attende oltre la scadenza di dispatch fra START_NATIVE e CLOSE_NATURAL e usa un nuovo permesso firmato per la seconda azione. Non avvia PixInsight.

Il pacchetto è riproducibile e il runtime scientifico interno è identico al precedente. Le nuove impronte del dispatcher, del verificatore e del manifesto vanno riportate nel soggetto e nei componenti di consegna prima di ripetere la revisione indipendente.