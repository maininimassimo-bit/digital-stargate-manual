# BKL-046 MARS DECam v4 — prova grafica con servizio in Sessione 0

Il 10 dicembre 2026 su DSG-Shared un servizio SCM temporaneo con SID ristretto,
in Sessione 0, ha verificato la prova firmata di una finestra Qt nella
sessione Windows 2. Il testimone grafico era un figlio del processo padre
vincolato a una prenotazione R4 viva nel registro di replica.

Il servizio ha verificato PID del peer della named pipe, PID e FILETIME della
finestra, HWND, sessione e impronta SHA-256 del PNG. Ha riletto la stessa
prenotazione prima e dopo la risposta e respinto la ripetizione della prova,
il FILETIME errato del chiamante e l'identità del padre dopo l'uscita.
La rilettura indipendente del PNG ha prodotto la stessa impronta del rapporto.

La chiusura del testimone e' avvenuta tramite un segnale della fixture.
Resta da qualificare la chiusura tramite mandato firmato vincolato alla
stessa richiesta e alla medesima prenotazione. Il rapporto riguarda il
collaudo tecnico con chiave effimera. Non attesta un'ammissione in produzione,
un avvio PixInsight o un esito scientifico. Al termine il servizio temporaneo
era assente, CURRENT.json canonico aveva la stessa impronta e il registro
canonico non conteneva una prenotazione attiva.

Avvia.ps1 e Qualifica.ps1 usano le dipendenze di progetto con i percorsi
e le impronte fissati nel secondo script. La schermata del testimone non
fa parte della consegna. L'impronta e' registrata in riscontro.json.
