# BKL‑051 · Verifica del mandato prima dell’ingresso R4

La verifica usa la radice F06 e il verificatore di autorità del launcher per controllare le firme, il legame ARB→RQ e il mandato Owner per gli esatti byte del piano e dell’autorizzazione di ambito. Ricostruisce il piano dal pacchetto congelato, controlla il suo ambito in Python e ricalcola l’impronta dell’istruzione di bootstrap prevista dal lancio. La finestra del mandato e quella dell’autorizzazione devono coprire i 240 secondi del piano.

Il replay usa chiavi effimere. Respinge il piano alterato, una firma Owner prodotta dalla chiave RQ e finestre troppo brevi sia nel mandato sia nell’ambito. La verifica non invoca la funzione del coordinatore e non usa il registro di produzione. Il mandato autentico e l’ammissione R4 appartengono ai passaggi successivi.
