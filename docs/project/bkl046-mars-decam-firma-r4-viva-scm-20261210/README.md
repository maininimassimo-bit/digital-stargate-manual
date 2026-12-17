# BKL-046 MARS DECam · firma V4 con prenotazione R4 viva

Su DSG-Shared un servizio temporaneo con SID ristretto in sessione 0 ha firmato i mandati di avvio e chiusura di prova con una chiave Ed25519 effimera custodita tramite DPAPI CurrentUser. Il firmatario ha riletto 16 volte una prenotazione viva in replica, verificando gli handle e i record prima e dopo l'emissione. I due mandati hanno la stessa prenotazione e sessione osservate da R4.

Un processo separato ha verificato entrambe le firme dalla chiave pubblica e ha respinto una modifica del profilo. Il servizio ha respinto il riscontro dopo l'uscita del padre. Il servizio temporaneo è stato rimosso e il coordinatore canonico è rimasto privo di prenotazione attiva.

La prenotazione e gli handle del collaudo erano reali nella replica. La preparazione dei materiali e la prova della finestra erano simulate e le chiavi erano di prova. Per la produzione restano da integrare i riscontri effettivi dei materiali e della finestra, da completare le attestazioni e le revisioni reali, e da ottenere l'ammissione R4. Nessun avvio di PixInsight.
