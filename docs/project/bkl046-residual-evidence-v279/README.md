# BKL-046 — Rendiconto v279 e aggiornamento del file di conoscenza

L’aggiornamento collega a DIFFUSE_BACKGROUND/2 due misure riproducibili sui dati ZTF del 22 giugno 2018. La prima usa 59 celle WCS comuni in M20. La seconda usa 121 celle per quadrante, su quattro CCD e quattro esposizioni contemporanee. Le 16 esposizioni per CCD sono tracciate per URL, ORIGNAME, OBSJD e impronta SHA-256. I controlli confermano un rialzo nel grezzo in più zone del piano focale. L’overscan attenua il contrasto grezzo con luglio di una quantità diversa per CCD, fino a circa 101 DN.

Le due misure hanno le stesse notti e stimatori diversi. La causa fisica resta aperta. Restano aperti i 25 assi di 7 famiglie e i 19 criteri Owner. Le aggiunte non costituiscono una prova PixInsight/MARS né completano il trasferimento GitHub storico.

Per riprodurre i due JSON, scaricare i sei file elencati in `fonti.json` ai commit indicati, rinominarli come le chiavi del manifest e salvarli in una sottocartella `fonti`. Eseguire `python -I -S -B consolida-v279.py . replica`. Il programma accetta soltanto l’indice e i contenuti con le impronte congelate. Due esecuzioni hanno prodotto byte identici.
