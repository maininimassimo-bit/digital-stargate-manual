# BKL-046 — Copie GitHub dei rapporti sorgente della conoscenza v1.146

La verifica confronta le dimensioni e SHA-256 dei 708 rapporti sorgente con i blob raggiungibili da due commit pubblici fissati, uno di main e uno del ramo di studio. I due alberi sono stati richiesti tramite l'identificativo esatto estratto dal rispettivo commit. Entrambe le liste risultano complete per l'API Trees. Il filtro per dimensione riduce il confronto a 282 blob distinti. Per tutti si verificano dimensione e identificativo Git e si ricalcola SHA-256 sul contenuto.

Zero dei 708 rapporti sorgente compare byte per byte nei due alberi esaminati. Il risultato non si estende ad altri rami, intera cronologia, release, Git LFS o repository privati. Versioni riserializzate, estratti e riferimenti sono fuori dal criterio di parità dei byte. Il confronto non autorizza la redistribuzione dello storico e non esegue upload di contenuti sorgente. Nessuna chiusura scientifica o prova nativa.

La custodia privata include l'indice storico con i locatori originali e le risposte degli alberi e dei blob. Per la replica offline passare al verificatore la radice estratta, il file indice, un nuovo percorso di uscita e la modalità offline. Il risultato pubblicato contiene solo conteggi e metadati della verifica.
