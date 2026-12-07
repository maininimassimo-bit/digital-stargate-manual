# BKL-046 · Custodia e rilascio incerto nell'API probe R4

Due esecuzioni hanno prodotto lo stesso riscontro SHA-256 2e8bbc7b8b8fc7e7ea4b4451ffa51a5515aab2357f55afde53145b3719cf9329. Ogni esecuzione verifica i nove casi di riferimento e aggiunge sei casi con processi figlio Node reali e registro simulato.

Prova terminale invalida e variazione della prenotazione attiva producono zero comandi di rilascio. Rifiuto del custode e uscita con codice 37 dopo la conferma producono un comando osservato e zero letture della ricevuta. La ricevuta con operazione difforme viene respinta dopo un comando e una lettura, con esito del rilascio incerto. Dopo un rilascio confermato una seconda invocazione viene respinta senza un secondo comando.

Per riprodurre, eseguire il file con Node dalla VM avente i due ingressi di riferimento nei percorsi fissati dal codice. Le copie di tali ingressi sono pubblicate nel commit 4e86bdd9e283fb6e8661a35219a23ff00902211a e i relativi hash sono verificati prima dell'esecuzione.

Nessun accesso al registro canonico, nessuna ammissione R4 e nessuna esecuzione PixInsight.