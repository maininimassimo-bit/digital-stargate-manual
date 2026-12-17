# BKL-046 · Consegna dello script IGAPS dal launcher

Il collegamento richiede l'ammissione prima dell'avvio dell'istanza pulita. Legge l'identità del processo posseduto, genera i tre file fissati e li deposita con creazione esclusiva. La directory di consegna e la radice numerica sono distinte, così lo script non occupa la directory che lo storage numerico riserva alla stessa richiesta.

Dopo la scrittura del ticket, il collegamento rilegge la prenotazione, PID, FILETIME, sessione, HWND, ticket e file generati. Registra una ricevuta esclusiva prima della consegna. Una risposta incerta conserva lo stato fallito e il collegamento non avvia una seconda consegna. Il callback post-uscita viene invocato dopo la ricevuta di inoltro.

Due repliche usano file reali, rendering dai moduli del fascicolo e capacità GUI simulate. Rifiutano ticket assente o estraneo, ticket o script modificato, prenotazione persa, identità diversa e risposta di consegna incerta. Il diniego iniziale non chiama l'avvio. Restano da legare il trasporto Win32 e il supervisore effettivo al candidato per la revisione. PixInsight è rimasto chiuso.
