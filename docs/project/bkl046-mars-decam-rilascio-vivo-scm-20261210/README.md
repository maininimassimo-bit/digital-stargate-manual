# BKL-046 MARS DECam v4 — rilascio R4 dopo chiusura firmata

Su DSG-Shared un servizio SCM temporaneo e ristretto in Sessione 0
ha verificato la prova firmata della finestra Qt nella sessione interattiva.
Il firmatario v4, con chiave effimera protetta tramite DPAPI CurrentUser,
ha emesso il mandato di chiusura per la stessa richiesta e prenotazione.

L'osservatore ha respinto una firma alterata, una richiesta diversa,
un mandato scaduto e un replay. Ha inviato WM_CLOSE dopo il mandato valido.
Il servizio ha verificato l'uscita del processo grafico tramite handle e
ha ottenuto il permesso di rilascio dal verificatore v4, che ne ha
respinto il riuso. Il firmatario ha letto 17 volte la prenotazione viva.

Il servizio ha poi verificato tramite handle l'uscita del padre con
codice 0. Solo allora l'osservatore ha inviato RELEASE al custode R4
della replica e ha ricevuto LEASE_RELEASED. Servizio e osservatore
hanno riletto la ricevuta e verificato che gli originali acquisito e
associato fossero intatti. Una verifica separata ha ricalcolato i tre
SHA-256 e confermato l'assenza di active.json nella replica e nel
registro canonico. Il servizio temporaneo risultava rimosso.

Le ricevute incluse sono della replica. Le approvazioni e il materiale
scientifico sono simulati. Il collaudo non ha avviato PixInsight.
