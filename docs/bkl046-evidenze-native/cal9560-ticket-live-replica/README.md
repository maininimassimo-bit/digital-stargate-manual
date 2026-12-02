# BKL-046 — Ponte in attesa dell'associazione R4

Il test avvia il custode R4 con un registro temporaneo. Il processo testimone apre il ponte figlio prima del ticket. Il custode associa il PID e il FILETIME dell’originale. Dopo l’associazione l’emittente verifica la vitalità Windows e pubblica il segnale. Il consumatore controlla la firma e il PID del padre, poi scrive un solo claim. Nel caso senza record originale non compare alcun segnale, il ponte scade e la prenotazione di prova resta trattenuta.

Riproduzione su DSG-Shared. Copiare in uno staging locale i quattro sorgenti del banco, startup_ticket.cjs e ticket.cjs dal renderer v783, e ticket-issuer.cjs dalla candidata di emissione. Eseguire replay.py con la cartella dei sorgenti, node.exe, coordinator.py installato e una nuova destinazione vuota. La prova usa un processo Node al posto di PixInsight e un firmatario effimero.
