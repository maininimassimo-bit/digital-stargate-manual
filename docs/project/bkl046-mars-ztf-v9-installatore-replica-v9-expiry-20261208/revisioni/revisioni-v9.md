# BKL-046 · Revisione indipendente del caso negativo v9

ARB e RQ hanno approvato il solo riscontro di replica. START ha superato due verifiche. La prima verifica di CLOSE ha restituito ZTF_PROBE_OBSERVER_TIME, 1.735 millisecondi dopo l'ingresso nella fase. Il verificatore Node effettivo controlla la firma del pacchetto e il binding prima di applicare il criterio temporale. Non è stata raggiunta la fase RELEASE.

La rilettura protetta successiva al collaudo ha rilevato active.json, byte identici al record acquisito, e il record del processo originale. La prova di uscita e la ricevuta di rilascio sono assenti. Nessun servizio temporaneo risulta residuo. INCOMPLETE è lo stato dell'orchestrazione nominale interrotta dal rifiuto atteso, non l'esito della controprova. Le revisioni si basano sul dossier esportato e sul codice.

L'approvazione riguarda solo il rifiuto di un'osservazione scaduta alla prima verifica CLOSE su DSG-Shared. Nessuna prova PixInsight, ammissione canonica o garanzia di latenza di produzione è stata attestata.

[Riscontro verificato](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/7e33f1b21c86521b79e33f128adbe16259c5ae7e)