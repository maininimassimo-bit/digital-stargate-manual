# BKL-046 — Chiusura del canale R4 v601

La candidata chiude il canale d'ingresso del custode e attende la sua uscita. In caso di errore dopo ORIGINAL_BOUND, conserva l'errore iniziale, chiude senza ritentare e segnala separatamente l'eventuale mancata conferma di uscita. Se un RELEASE è già partito ma manca la conferma, il risultato va accertato dal registro. La chiusura del canale, da sola, non dimostra lo stato della prenotazione.

Il test su DSG-Shared ha usato il coordinatore installato e un registro separato su O:. Il caso positivo ha prodotto un rilascio, mentre uscita anomala del padre, custodia parziale e guasto nella lettura dei record hanno fatto terminare il custode lasciando la prenotazione di prova trattenuta e senza ricevuta di rilascio. Il banco ha controllato l'uscita senza chiudere il canale al posto della candidata.

Candidata da revisionare prima dell'uso nativo. Il conteggio dei reperti era simulato. Il registro di produzione e PixInsight sono rimasti fuori dalla prova.
