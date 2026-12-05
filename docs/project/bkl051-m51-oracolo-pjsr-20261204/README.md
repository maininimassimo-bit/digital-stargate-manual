# BKL-051 — Verifica dell'aritmetica di coppia su flat M51 reali

Sulle cinque coppie L-Pro di CAL-SERIES-04 sono state eseguite in Node le due funzioni numeriche PJSR archiviate, con le impronte del produttore storico e di quello corretto. Per ogni coppia si confrontano sinistra, destra e differenza sul frame completo e sulle nove regioni fissate. L'oracolo Python ricostruisce medie e varianze da totali interi sui file verificati.

| Versione | Confronti entro tolleranza | Errore massimo rispetto al limite |
| --- | ---: | ---: |
| Storica | 144/150 | 3,24 volte |
| Corretta | 150/150 | 0,00719 volte |

I sei superamenti storici riguardano il frame completo, sugli assi sinistro o destro. La correzione risolve i superamenti anche su immagini reali, con la stessa tolleranza del controllo sintetico. Valida esclusivamente il calcolo offline sui casi considerati. La qualificazione nell'host PJSR, le firme sul soggetto corretto e l'ammissione R4 restano distinte.

Due repliche identiche su K:. SHA-256 `e6df16f31441d50cbb74cc89e3f5bddaec56df3f1a509bed35897884d9d32bdf`. Nessun avvio PixInsight e nessuna chiusura scientifica.
