# BKL-046 — Effetto della maschera DQ sulla varianza nei grezzi ZTF

Il confronto riguarda il 22 giugno e il 9 luglio 2018, CCD 08, 12, 14 e 15 Q1. Otto maschere integrali di archivio sono identificate per impronta, istante e immagine d’origine. Per ciascuna immagine si verifica l’orientamento grezzo tramite confronto dei gradienti con un ritaglio scientifico calibrato. Le celle da 256 pixel sono accoppiate via WCS senza interpolare i pixel. Lo scarto geometrico massimo ai punti di controllo è inferiore a 0,73 pixel.

Si applica la stessa misura sulle stesse celle, con tutti i pixel e poi con i soli pixel DQ=0 in entrambe le pose. Il supporto DQ comune è almeno il 50% per cella, con almeno il 25% delle coppie adiacenti disgiunte disponibili per direzione. Restano 121 celle per CCD08, CCD12 e CCD15 e 110 per CCD14. L’estimatore MAD, la correzione approssimata per la quantizzazione e la sottrazione della variazione di overscan derivano dal protocollo precedente.

| CCD | Rapporto osservato/Poisson nominale senza maschera | Rapporto con DQ=0 |
| --- | ---: | ---: |
| 08 | 1,63–1,68 | 1,13 |
| 12 | 1,45–1,46 | 1,11–1,12 |
| 14 | 1,98–2,08 | 1,21–1,24 |
| 15 | 1,48 | 1,12–1,13 |

Gli intervalli coprono le due direzioni, non sono intervalli di confidenza. La maschera riduce l’eccesso mediano appaiato di circa 11–26 DN², ma in tutte le celle ammesse resta un aumento di varianza al netto dell’overscan. Con DQ=0 i valori mediani rimanenti vanno da circa 35 a 43 DN². La selezione dei pixel spiega gran parte del divario dal modello nominale nelle celle osservate. La maschera non distingue il contributo individuale dei diversi tipi di sorgenti e anomalie. La causa fisica del residuo e la sua riproduzione nativa restano aperte.

Due esecuzioni hanno prodotto lo stesso SHA-256 per `riscontro-v2.json`. Le maschere integrali sono conservate su H: con i riferimenti in `inputs.json`. Il programma riusa i manifest e i lettori congelati; eseguire `python -I -S -B misura.py <nuovo-riscontro.json>` sulla VM con i percorsi indicati nel sorgente. Nessuna esecuzione PixInsight o chiusura scientifica.

- [ZTF Science Data System — definizione delle maschere](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_pipelines_deliverables.pdf#page=78)
- [Protocollo precedente su rumore e overscan](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/9f155fbad32eabc65b8f1c4f9e35d96772d815cc/docs/project/bkl046-ztf-raw-noise-overscan-controls-20261207)
