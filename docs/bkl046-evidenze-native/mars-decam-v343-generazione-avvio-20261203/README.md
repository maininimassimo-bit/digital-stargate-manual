# BKL-046 · Generazione dell’avvio MARS v343

Il test rilegge i file della candidata per impronta. Node calcola il manifesto dei nove moduli del launcher e conferma l’identità del parent corretto. Rifiuta un’impronta di deployment errata e una directory dei claim assente.

Il generatore Python produce due volte gli stessi byte. La dichiarazione PJSR lega nonce, prenotazione, slot 221, descrittore e percorsi Gaia fissati. Node controlla la sintassi JavaScript senza eseguire il codice né interpretare la direttiva PJSR. I test rifiutano uno slot, un’operazione, argomenti, un nonce o un descrittore difformi e una directory già occupata. Un rifiuto dell’autorità consuma il tentativo prima della scrittura dello script e prima dell’inventario dei processi.

La prenotazione e l’autorità del test sono sintetiche. Restano da qualificare la sessione R4, il comportamento dello slot nel processo PixInsight e le revisioni di produzione.

Per riprodurre usare verifica.py con la candidata archiviata su O, il percorso assoluto di Node, una directory nuova su O e un percorso di rapporto assente. [Correzione del collegamento dei moduli](../mars-decam-v343-cablaggio-20261203/README.md)
