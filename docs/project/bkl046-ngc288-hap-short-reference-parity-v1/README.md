# BKL-046 — Prodotti HAP alternativi delle pose brevi NGC288

Si confrontano sullo stesso chip i 24 picchi delle due pose brevi NGC288. I prodotti HAP e i FLC classici sono vincolati per SHA-256. Gli header verificano identità, durata, gain, correzione CTE e griglia del rivelatore.

Tutti i 24 picchi mantengono valore DQ 4096 nei prodotti HAP. I valori SCI entro 3 px sono identici per tutti i 24 riquadri. Entrambi i log HAP indicano che il passo Driz_CR del processamento documentato era disattivato. Dunque i prodotti alternativi conservano il flag già osservato, anche se questi due passaggi HAP non eseguono il rifiuto. Il log non ricostruisce ogni passaggio precedente e non stabilisce quando il flag è stato scritto per la prima volta.

I 12 confronti fotometrici restano esclusi dal requisito sul nucleo. Una prova sulla qualità del flusso richiede una calibrazione separata verificabile dai RAW o osservazioni indipendenti utilizzabili. Nessuna esecuzione PixInsight o chiusura scientifica.

La replica offline usa i due HAP FLC, i log archivistici e il dossier NGC288 precedente. [Selezione NGC288](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/efff377443d42d6f20a203f0e89a77773dae4746/docs/project/bkl046-ngc288-saturated-trail-short-visit-support-v1) · [Archivio MAST](https://mast.stsci.edu/)
