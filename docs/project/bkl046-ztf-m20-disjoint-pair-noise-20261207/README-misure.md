# BKL-046 — Ripetizione sui grezzi della coppia M20 del 31 luglio e 19 maggio

La coppia è stata fissata prima delle misure di rumore secondo il contrasto nei log calibrati. Nessuna esposizione è condivisa con la serie centrata sul 22 giugno. Sono verificati 22 dei 24 prodotti richiesti. Per il CCD14 del 19 maggio mancano la maschera e il ritaglio calibrato. Le due richieste dirette hanno restituito HTTP 404 e il CCD14 non figura nell’inventario dei prodotti scientifici di quella posa. Il CCD14 è conservato nel rapporto come escluso.

Si applica lo stesso protocollo alle 363 celle di cielo idonee nei CCD 08, 12 e 15 Q1. Ogni direzione usa soltanto celle misurabili con tutte le quattro selezioni. Escludere i pixel segnalati come sorgenti in almeno una delle pose riduce l’eccesso mediano appaiato di **24,85–48,66 DN²** tra CCD e direzioni. Escludere soltanto tutti gli altri bit presenti riduce le mediane di **0,11–0,29 DN²**. Con DQ=0 il rapporto con la variazione di Poisson a guadagno nominale è **1,11–1,16**.

La coppia aggiunge una ripetizione con una diversa posa brillante e una diversa posa di controllo. La scelta sulla base del contrasto nei log limita la generalizzazione. I risultati riguardano il comportamento delle selezioni e non identificano la causa del residuo né misurano il guadagno in modo indipendente. Due esecuzioni hanno prodotto lo stesso SHA-256 per il rapporto. Nessuna esecuzione PixInsight o chiusura scientifica.

I FITS verificati sono su H:. Il manifest dell’acquisizione riporta URL, impronte, dimensioni e istanti. I due inventari focali e il primo tentativo di acquisizione sono inclusi nell’archivio H:/K:. Il programma di misura rilegge l’acquisizione definitiva con la sua impronta SHA-256 e riusa i lettori congelati del confronto precedente.

- [Protocollo di selezione](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/3c0986bd87e85a0a9c5c401576bbdd18f4f81fb4/docs/project/bkl046-ztf-m20-disjoint-pair-selection-20261207)
- [Protocollo delle selezioni DQ](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/5d4f87173efd1954ae062855f42f64f094173805/docs/project/bkl046-ztf-raw-noise-dq-bit-contrast-20261207)
