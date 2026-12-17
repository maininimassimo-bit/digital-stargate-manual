# BKL-046 — Protocollo Debayer PixInsight per clipping RGB

Ingresso. Sei ritagli Bayer di 64 × 64 salvati come FITS unsigned a 16 bit con scala unitaria, schema RGGB e offset di parità zero. inputs.json lega ciascun FITS ai codici del ritaglio originale.

Prova ammessa. Nella stessa nuova istanza PixInsight, usare Debayer con RGGB esplicito, interpolazione Bilinear e uscita RGB combinata. Salvare i sei prodotti separati in una directory nuova come XISF Float32 planari little-endian senza compressione con suffisso _d. Registrare build, parametri del processo, impronte degli ingressi, log di uscita e ricevuta R4. Nessuna modifica alle preferenze globali.

Confronto. verify.py rilegge i FITS e i relativi XISF, confronta l’interno 60 × 60 per canale con l’oracolo bilineare e applica offline il guadagno controllato. La tolleranza assoluta sui campioni normalizzati è 2e-7. Un campione troppo vicino al limite viene respinto come ambiguo. Il rapporto del verificatore da solo non attesta un’esecuzione nativa. La prova distinta sulla normalizzazione PixInsight resta aperta.

Il collaudo del verificatore ha usato sei prodotti XISF generati dall’oracolo, 18 canali e 64.800 campioni interni. Lo scambio di rosso e blu è stato respinto. Per riprodurre questo collaudo, passare a test.py la radice della fixture CFA, la cartella inputs, una destinazione nuova e verify.py. Nessun avvio PixInsight.
