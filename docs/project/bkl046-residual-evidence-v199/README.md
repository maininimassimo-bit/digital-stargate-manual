# BKL-046 · Sorgente candidato PJSR dei 12 byte

Il generatore verifica l'impronta di sei sorgenti e produce un singolo script v8-private vincolato a percorso, nonce e descrittore. Lo script chiede al supervisore il contesto iniziale, l'identità del processo e la consegna all'helper. Ogni risposta deve riportare la sequenza e il digest della richiesta effettiva. Il caso valido rilegge le sentinelle e pubblica la ricevuta usando il percorso PJSR già collaudato.

Due esecuzioni dello stesso script generato con API PJSR simulate hanno prodotto lo stesso rapporto. Sono stati coperti 15 scenari. Una risposta del supervisore con digest difforme è stata respinta prima di avviare l'helper. Il sorgente esemplificativo usa un nonce e un descrittore di collaudo.

Il supervisore Python deve ancora servire il nuovo scambio usando gli handle originali e il registro R4. Seguono revisione del launcher esatto e ammissione. Nessun avvio PixInsight.
