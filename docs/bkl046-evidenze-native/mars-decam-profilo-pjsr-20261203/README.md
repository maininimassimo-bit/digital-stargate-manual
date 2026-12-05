# BKL-046 · Ingresso PJSR del profilo sulla pipe originale

Il produttore configura Gaia e XSPD nel profilo isolato e invia al padre i riferimenti del catalogo iniziale, della riesportazione e della conferma finale. Ogni risposta deve riportare la SHA-256 della richiesta. Solo dopo l’ultima conferma il codice consegna la stessa pipe al produttore scientifico con i pin del profilo.

Due repliche con API simulate hanno raggiunto il punto di ingresso scientifico con tre riscontri validi. Una conferma iniziale alterata, una rilettura diversa, la conferma finale mancante o Gaia indisponibile hanno fermato l’avvio della sequenza. In tutti i casi la pipe è stata aperta e chiusa una sola volta.

L’ingresso richiede un piano per il singolo tentativo e il padre connesso al processo originale. Resta da assemblare questa revisione della libreria con il launcher padre e qualificare le API nella build PixInsight dopo ammissione R4. Nessuna prova nativa o chiusura scientifica.
