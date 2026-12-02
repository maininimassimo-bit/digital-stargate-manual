# BKL-046 — Rilettura del rilascio CAL-9560

La candidata conferma il rilascio soltanto dopo aver ricevuto la conferma del custode e riletto i record. Verifica che active.json sia assente, che l’originale conservi la sua impronta e che la ricevuta corrisponda ai campi della prenotazione trattenuta e riporti l’uscita zero.

Il collaudo usa il codice R4 installato in un registro temporaneo. Nei due casi in cui la vista di rilettura è mancante o difforme, il custode ha effettivamente rilasciato la prenotazione temporanea, ma il launcher non dichiara il rilascio verificato. Il comando non viene ritentato. Lo ZIP alterato viene invece respinto prima dell’invio del comando.

Riproduzione su DSG-Shared come nel collaudo saturation-release-r4-replica, usando exit_receipt.cjs, consumer-tail.cjs e replay.py di questa directory. Il firmatario e la finestra sono di prova. Le metriche vengono riutilizzate dallo ZIP v785.
