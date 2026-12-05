# BKL-046 · Riscontro R4 della cattura BackgroundNeutralization v596

Il verificatore usa copie di `acquired.json`, `original.json` e, quando disponibile, `released.json` nel formato del coordinatore installato. Le confronta con le identità Win32 attese del padre e di PixInsight e con il riscontro degli artefatti v595. Controlla l'ordine di acquisizione, avvio, uscita e rilascio, l'impronta dell'eseguibile e la corrispondenza della prenotazione.

Il caso sintetico con 24 ricevute conclude che la catena di rilascio è coerente. L'interruzione simulata conserva tre ricevute ed espone l'assenza del record di rilascio. Nove prove negative comprendono ricevuta di un'altra prenotazione, PID con ora di creazione diversa, rilascio precedente all'uscita e uscita di PixInsight con codice diverso da zero. Due esecuzioni hanno prodotto lo stesso rapporto.

Le impronte attese devono essere fornite dal percorso autorizzato di custodia. Il verificatore non concede ammissioni, non comanda il coordinatore e non avvia PixInsight. Sul registro reale la prenotazione BKL-046 risulta ancora trattenuta. Il launcher operativo e la revisione indipendente del pacchetto completo restano da qualificare.
