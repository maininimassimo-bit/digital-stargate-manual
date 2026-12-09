# BKL-046 — ripristino da GitHub del rendiconto v389

La prova parte da una cartella vuota. Recupera quattro file dal commit v389 e 22 dipendenze dai commit indicati nel manifesto. Ogni file remoto è verificato con SHA-256 e identificatore del blob Git. Usando il consolidatore recuperato da GitHub, due esecuzioni ricostruiscono byte per byte il file di conoscenza e il registro dei residui pubblicati.

Il ripristino non richiede gli archivi locali come input. Le due copie ZIP conservano il consolidatore, il manifesto e tutti i 22 file recuperati per un replay offline. Questa verifica riguarda l'incremento v389 e i due documenti del genitore che usa come input. Rimangono aperti la baseline finale e il ripristino dell'intera storia e degli archivi.

Eseguire ripristina.py con GitHub CLI autenticato e passare il percorso di una nuova directory. L'unico runtime di calcolo è Python, senza dipendenze esterne oltre a GitHub CLI.
