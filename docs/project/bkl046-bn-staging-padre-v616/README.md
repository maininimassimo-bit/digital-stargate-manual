# BKL-046 — Preparazione vincolata al padre R4 v616

Il modulo controlla il messaggio del client, l'identità Windows fornita dal padre e i byte dei record active, acquired e original. Produce binding, matrice e sorgente PJSR con impronte fissate. I file vengono scritti in una cartella nuova e riletti dalla destinazione.

Il test ha usato i record autentici del coordinatore nella prova isolata v607. Ha respinto cinque condizioni, fra cui padre diverso, richiesta diversa, record alterato, rilascio già presente e destinazione esistente. Questo replay non prova che il padre abbia raccolto l'identità mentre il custode era vivo. L'ingresso effettivo dovrà fornire le letture dal registro corretto durante la prenotazione e acquisire dal sistema l'identità del processo corrente. La sorgente generata dalla fixture non è stata eseguita in PixInsight.
