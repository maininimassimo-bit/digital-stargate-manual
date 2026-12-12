# BKL-046 — Rilascio CAL-9560 in una replica del coordinatore R4

Il test avvia il custode R4 con un registro temporaneo e lega un figlio Windows benigno usando PID e FILETIME misurati. Il chiamante collega la verifica della ricevuta alla pipe del custode già aperta. Nel caso valido il custode riceve un solo RELEASE e scrive la ricevuta dopo l’uscita del figlio. Con lo ZIP alterato la pipe non riceve RELEASE, la prenotazione resta presente e la ricevuta di rilascio resta assente.

La finestra, il marcatore e il firmatario sono di prova. Le metriche vengono rilette dallo ZIP v785 e riconfezionate per il processo testimone. Il custode usa il codice installato con inventario PixInsight simulato vuoto e registro temporaneo. Il test non attesta un’ammissione canonica o un risultato scientifico.

Riproduzione su DSG-Shared. Concatenare la candidata exit_receipt.cjs con consumer-tail.cjs in una copia temporanea e passare a replay.py i percorsi di coordinator.py, node.exe, della copia concatenata, dello ZIP v785 e di una cartella temporanea vuota.
