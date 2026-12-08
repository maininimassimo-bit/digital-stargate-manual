# BKL-046 · Durata della custodia legata ai byte del piano

Il piano congelato dell'API probe BKL-051 indica un budget cooperativo di 3600 secondi. La revisione proposta mantiene quel limite e descrive esplicitamente la revoca del job dell'operazione, i prerequisiti di isolamento, l'intervallo in cui l'istanza originale può restare attiva e la conservazione della prenotazione quando il rilascio è incerto. Le clausole aggiunte sono soggette alla revisione indipendente del piano esatto.

Il lettore Node e quello Python confrontano byte, lunghezza e SHA-256 con il pin già autenticato dal chiamante. Entrambi leggono una sola dichiarazione canonica della durata e respingono il predecessore privo della dichiarazione, pin cambiati, duplicati, limiti invalidi e testo ambiguo. Il test esegue entrambi i lettori sui medesimi byte in 15 scenari. Il risultato positivo dimostra la lettura del limite, mentre la catena operativa deve ancora vincolare il pin all'effettivo descrittore approvato e collegarlo all'handshake R4 del custode e del padre.

Il piano originale è incluso per il confronto e conserva la sua impronta. La revisione è una proposta separata. Il banco non richiede ammissione e non avvia PixInsight.

Riproduzione su DSG-Shared, da copia estratta, con Node del runtime Codex:

    node banco.cjs replica.json