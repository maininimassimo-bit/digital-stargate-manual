# BKL-046 — custodia DPAPI del firmatario DECam

L’adattatore collega il firmatario candidato al modulo DPAPI già verificato per il progetto. Accetta solo richieste canoniche di avvio e chiusura, dell’iscrizione e del grant fissati. Confronta l’impronta del blob e riapre la chiave attraverso il helper Windows nel contesto prescritto. Restituisce la firma al firmatario, che la verifica rispetto alla chiave pubblica attestata.

Sei casi su DSG-Shared hanno verificato firma e verifica dei permessi con DPAPI CurrentUser e una chiave Ed25519 temporanea. Sono stati respinti un blob alterato, un contesto con chiave pubblica diversa, un’azione estranea, un’iscrizione diversa e un campo duplicato.

Il test è stato eseguito sotto il token interattivo. Non qualifica il token del servizio Windows. La chiave temporanea non è stata scritta in chiaro su disco e il test non ha chiesto l’ammissione R4 né avviato PixInsight.
