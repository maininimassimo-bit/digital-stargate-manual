# BKL-046 — Pose brevi HST indipendenti per le scie GO9433

La ricerca MAST per centro del campo, ACS/WFC, filtro F606W e tempo fino a 15 secondi ha restituito sette righe, comprese associazioni e prodotti derivati. La verifica ha individuato cinque FITS pubblici candidati, tutti acquisiti e controllati per dimensione, SHA-256 e intestazioni. Il programma 9453 è stato cercato separatamente nella risposta CAOM per confronto.

Le pose da 5 secondi `j8c002o6q` e `j8c012pnq` del programma 9018 coprono tutti e 24 i pixel proiettati delle quattro regioni. Il DQ è zero ai pixel proiettati e le finestre da 7×7 non contengono il flag 256. Entrambe riportano CCDGAIN 1. I due membri a esposizione zero delle stesse associazioni sono esclusi dal confronto fotometrico.

Nella posa da 10 secondi `j9dw06xoq` del programma 10569 ogni regione contiene saturazione. Per tutti i 24 pixel proiettati, la relativa finestra da 7×7 contiene almeno un pixel con flag 256. Questa posa riporta CCDGAIN 2.

La selezione si basa sulla geometria WCS dei FITS. Le due pose da 5 secondi sono candidate per la registrazione su stelle di controllo e per il confronto con A8, con verifica delle differenze di guadagno prima di qualsiasi inferenza di linearità.

Dati HST/ACS ottenuti dall'archivio Mikulski Archive for Space Telescopes dello Space Telescope Science Institute. [Documentazione del servizio MAST](https://mast.stsci.edu/api/v0/_services.html)
