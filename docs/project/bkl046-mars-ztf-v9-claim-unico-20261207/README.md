# BKL-046 MARS/ZTF v9, iscrizione univoca

Il controllore consuma l'iscrizione una sola volta e associa il record alla prenotazione R4, alla sessione e all'identità del padre. Il firmatario e il verificatore rileggono lo stesso legame. Il controllore verifica il registro R4 prima e dopo l'associazione e invia il contesto al padre soltanto se l'associazione riesce.

Il collaudo con processi distinti usa pipe locali, DPAPI CurrentUser e chiavi effimere. Verifica cinque condizioni di rifiuto per il record e controlla che i due record restino identici dopo l'uso. Il collaudo R4 in replica usa il controllore e un padre con una finestra Qt testimone. Quando l'associazione viene respinta, la prenotazione in replica resta trattenuta e il padre non riceve il contesto.

Restano da qualificare il firmatario con il token SCM ristretto in Sessione 0 e il collegamento al padre scientifico completo. I test non hanno richiesto l'ammissione reale, avviato PixInsight o chiuso criteri scientifici.
