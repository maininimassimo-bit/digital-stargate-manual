# BKL-046 — Collegamento del banco aperture a R4

L'endpoint controlla che il proprio processo padre sia il figlio numerico atteso. Il verificatore Python apre e mantiene gli handle del figlio e dei tre ruoli R4. Verifica PID, FILETIME, parentela, impronte dei record e operazione prima di autorizzare le richieste di deposito. La sorgente richiede espressamente l'operazione aperture e il suo manifest.

Il collaudo usa il codice del coordinatore installato e registri separati. Usa pipe e processi Windows reali, con un testimone Node al posto di PixInsight. Il primo controllo negativo usa una prenotazione bilineare ancora attiva. Il secondo altera il FILETIME del figlio. Le due prove devono conservare attive le rispettive prenotazioni di replica e lasciare vuota la destinazione.

Il sigillo e la verifica dell'oracolo appartengono all'operazione aperture. La prova non qualifica l'ABI ExternalProcess di PixInsight. Restano il bootstrap PJSR e il collegamento alle approvazioni dell'esatto pacchetto, l'acquisizione della finestra e l'archiviazione post-uscita prima del rilascio canonico. NOISE_FLUX/3 resta aperto.