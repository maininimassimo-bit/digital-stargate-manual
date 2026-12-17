# BKL-046 · Copertura SkyMapper oltre il ritaglio centrale

Il servizio SkyMapper DR4 ha rifiutato la richiesta singola di 0,60° con limite di 0,17° sull'ascensione retta. Ho quindi interrogato 16 centri per campo sulla griglia TAN DECam con ritagli da 0,16°, banda r e criterio `COVERS`. Ho conservato le risposte CSV e le richieste effettive. [Interfaccia SkyMapper SIAP](https://skymapper.anu.edu.au/how-to-access/)

| Campo | Tessere coperte da almeno una posa da 100 s | Tessere coperte da almeno due epoche | Punti comuni verificati su una tessera periferica |
| --- | ---: | ---: | ---: |
| Orion | 12 / 16 | 4 / 16 | 3.886 / 4.225 |
| M20 | 12 / 16 | 4 / 16 | 4.206 / 4.225 |

Le prime due colonne contano le tessere che il servizio segnala integralmente coperte da un singolo CCD. Le tessere escluse possono avere copertura parziale. Per ciascun campo ho verificato due epoche sulla tessera condivisa più lontana dal centro, scegliendo in ordine di coordinate in caso di parità. Ho scaricato scienza e maschera per le quattro immagini selezionate. La rilettura controlla WCS, banda e identità delle pose. Conta solo i punti con quattro vicini finiti senza flag in entrambe le immagini. La replica offline ha prodotto gli stessi byte.

Il risultato aggiunge un controllo periferico al [confronto centrale](BKL-046-MARS-DECAM-SKYMAPPER-VALIDAZIONE-SPAZIALE-v1.md). Restano da confrontare i flussi periferici con DECam e da determinare il supporto ai bordi e nelle zone fra CCD. Nessuna chiusura scientifica e nessun nuovo avvio PixInsight.

SHA-256 archivio H di `BKL046-MARS-DECam-SkyMapper-campo-v1.zip` `60f802aa14ef992763e2370d565c4b2791cebede7cb60e7e5c5b233c0fc5e775`.
