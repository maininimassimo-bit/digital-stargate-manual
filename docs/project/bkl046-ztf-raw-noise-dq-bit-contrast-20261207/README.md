# BKL-046 — Bit di sorgente e altri bit DQ nei grezzi di M20

Il confronto mantiene le stesse 473 celle accoppiate via WCS del 22 giugno e 9 luglio 2018, CCD 08, 12, 14 e 15 Q1. La maschera per ogni posizione è l’OR dei bit delle due epoche. Si misurano quattro selezioni sulle stesse celle, con tutti i pixel, senza bit di sorgente 1 e 11, senza tutti gli altri bit presenti, oppure con entrambi i gruppi esclusi. Le selezioni senza maschera e DQ=0 riproducono le mediane del rapporto precedente. Ogni direzione usa soltanto celle misurabili con tutte e quattro le selezioni.

- Escludendo soltanto le posizioni con bit di sorgente, la riduzione mediana appaiata dell’eccesso di varianza è di **11,37–26,00 DN²** tra CCD e direzioni.
- Escludendo soltanto le posizioni con altri bit presenti, la riduzione mediana appaiata è di **0,002–0,053 DN²**. Questo gruppo è raro nelle celle esaminate: la selezione corrispondente conserva almeno il 99,96% dei pixel nelle mediane dei quattro CCD.
- Escludendo i bit di sorgente, il rapporto con l’aumento di varianza di Poisson a guadagno nominale è già **1,11–1,24**, pari all’intervallo DQ=0 alla precisione riportata.

Il confronto distingue l’effetto delle selezioni sui pixel. Non stima il contributo di ciascuna sorgente o anomalia, non identifica la causa fisica del residuo e non misura il guadagno in modo indipendente. I valori sono descrittivi per le due notti e le celle fissate. Restano applicabili i limiti del modello di quantizzazione e dell’overscan.

Il verificatore rilegge il codice e il rapporto precedenti, le maschere e i FITS grezzi già congelati. Un caso sintetico verifica le quattro selezioni dei bit. Due esecuzioni hanno prodotto byte identici per il rapporto. Nessuna esecuzione PixInsight o chiusura scientifica.

- [ZTF Science Data System — bit delle maschere](https://web.ipac.caltech.edu/staff/fmasci/ztf/ztf_pipelines_deliverables.pdf#page=78)
- [Protocollo appaiato e manifest delle maschere](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/58169fa1d7073bf6241944679967c66aa32a06b9/docs/project/bkl046-ztf-raw-noise-joint-dq-sky-20261207)
