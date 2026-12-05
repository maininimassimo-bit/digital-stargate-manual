# Inventario Python incorporato nel preflight F06

Il collaudo estrae dal modulo installato il codice Python che il launcher passa al processo figlio. I byte del modulo e degli interpreti sono verificati prima dell'esecuzione. Il figlio Python è reale e il controllo del PID del padre usa il processo Node che l'ha effettivamente creato. Il modulo usato dal figlio per le risposte dell'inventario è una fixture isolata.

Sono stati verificati undici scenari. Il figlio restituisce il conteggio atteso nei due inventari coerenti, incluso quello che contiene PixInsight. Respinge nove casi con impronta difforme, padre diverso, Windows Session 0 assente o incoerente, sessione grafica diversa oppure inventari discordanti. Nel caso di impronta difforme la fixture non viene eseguita. Il collaudo complementare Node verifica il rifiuto finale dell'inventario che contiene PixInsight.

Eseguire con Node 24.22.3 passando a inventario-python-collaudo.cjs il percorso del modulo preflight-runtime.cjs, quello dell'eseguibile Python e un percorso d'uscita nuovo. Due esecuzioni hanno prodotto lo stesso SHA-256 35edeb77297531d620c55ff35819bb77fe5d41e6b14c44e9ed49c55b7c1ccd68.

Il collaudo copre il trasporto Node/Python e l'interpretazione dell'inventario. Restano da verificare l'inventario di produzione sul candidato ammesso e la prova scientifica nativa.
