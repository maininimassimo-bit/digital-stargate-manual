# BKL‑051 · Consegna della fiducia verificata al congelamento

`acquisisci.cjs` legge l’attestazione pubblica della PR #659. Verifica repository, autore, commit, contenuti, quattro ruoli e validità temporale tramite il verificatore congelato. Rilegge il commento e consegna su stdout la ricevuta e gli stessi byte pubblici, codificati in base64. In caso di errore il comando restituisce esito non zero e nessuna consegna. L’output è destinato al prossimo congelamento F06. Le revisioni e il mandato operativi restano separati.

Il replay combina risposte GitHub di prova, quattro chiavi effimere e il verificatore effettivo contro la candidata e il materiale fissati. Conferma la consegna byte per byte e sette rifiuti. Non sono state emesse autorizzazioni e non è stata ottenuta fiducia di produzione nel replay.
