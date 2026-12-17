# BKL-046 — Livelli di cielo osservati e separabilità tra notti ZTF

Il calcolo rilegge otto ritagli ZTF r e le rispettive otto maschere, con quattro notti distinte per campo. La griglia da 64 px è ancorata alla prima posa. I centri sono trasferiti alle altre pose tramite WCS e ciascun riquadro ha almeno l'80% di pixel finiti con DQ zero in tutte le notti. Il confronto usa le stesse celle e lo stesso numero di righe. Nel primo caso ripete la mediana temporale della singola cella. Nel secondo usa il livello realmente osservato in ogni posa. Entrambi applicano lo stesso modello diagonale di fondo e guadagno, in coordinate di cielo.

| Campo | Celle comuni | Settori con almeno quattro celle | Condizionamento con mediana ripetuta | Condizionamento con livelli osservati |
| --- | ---: | ---: | ---: | ---: |
| Orione | 1187 | 16/16 | 351,19 | 3,50 |
| M20 | 56 | 7/16 | 242,16 | 7,88 |

Per Orione, omettendo una notte per volta, il condizionamento resta tra 3,32 e 4,55. Per M20, omettendo il 22 giugno 2018, sale a 197,63. In quella posa la mediana del supporto comune è 1,707 volte il livello nominale del banco. Le altre tre pose sono comprese tra 0,986 e 1,000. Il confronto scalare per notte riproduce quasi interamente il risultato, coerentemente con una differenza globale nel livello misurato.

Le mediane provengono da immagini scientifiche ZTF già elaborate. Una variazione di fondo osservato non costituisce una misura indipendente della dose ottica o del guadagno del sensore. Il banco quantifica il condizionamento per il modello scelto e conserva l'insufficienza di copertura spaziale di M20. Il controllo per settore è riportato soltanto per i settori con almeno quattro celle, dopo il rifiuto della copertura completa per M20. I riquadri traslati e arrotondati condividono il centro di cielo entro l'approssimazione WCS del banco, con pixel effettivi differenti. Restano da verificare la separabilità fisica, la calibrazione indipendente e il comportamento nella prova nativa. Nessuna chiusura scientifica.

I sedici file d'ingresso sono verificati con SHA-256 e lunghezza. Le dimensioni FITS sono lette in ordine asse X/Y e confrontate con le dimensioni NumPy Y/X. Le due esecuzioni hanno prodotto lo stesso riscontro byte per byte.
