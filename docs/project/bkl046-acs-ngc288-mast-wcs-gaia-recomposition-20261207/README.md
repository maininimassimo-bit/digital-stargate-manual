# BKL-046 — Astrometria indipendente per la ricomposizione NGC288 con WCS MAST

I FLT brevi ricalibrati localmente contengono le stesse matrici SCI ed ERR dei corrispondenti MAST, ma le loro intestazioni non contengono la stessa soluzione astrometrica e le tabelle di distorsione. Il confronto verifica le impronte delle due versioni, l’identità della geometria di rivelatore e l’uguaglianza dei ritagli. La fotometria e i flag DQ provengono dai FLT locali. Si usa la WCS completa MAST per proiettare e rifinire le posizioni astrometriche.

Sulle otto sorgenti escluse dal fit, le proiezioni WCS locali distano 37,57–88,29 pixel dai centri di controllo. Le proiezioni MAST distano 0,17–0,66 pixel prima del fit. Con la WCS MAST, tutti e quattro i fit delle pose brevi passano, con P90 di verifica tra **0,360 e 0,403 pixel**, sotto la soglia conservata di 0,75. La fascia G, il numero minimo di ancore e l’esclusione delle otto sorgenti sono quelli dell’esperimento precedente.

Le 23 coppie sorgente–posa già escluse restano escluse. Le 41 coppie rimanenti generano 164 combinazioni di guida e fondo. In 124 il supporto comune dell’apertura è insufficiente. Le 40 misurabili riguardano 11 coppie sorgente–posa, due sorgenti e sette pose lunghe. Tutti i metodi usano gli stessi pixel e la stessa posa breve di riferimento allineata con Gaia.

| Metodo | Errore mediano assoluto di flusso | Entro 5% | RMS mediano residuo al bordo, e⁻/s |
| --- | ---: | ---: | ---: |
| Somma diretta con scia | 1,77% | 36/40 | 402,07 |
| Coseno 3 px, guida allineata su Gaia | 2,44% | 25/40 | 113,94 |
| Coseno 3 px, guida allineata sulle ali | 4,24% | 24/40 | 176,42 |

L’allineamento Gaia migliora il bordo rispetto alla somma diretta in tutti i 40 confronti, ma migliora l’errore assoluto di flusso in 10. Il confronto misura due proprietà distinte e riusa le stesse pose brevi. Non seleziona un metodo generale di ricomposizione. Due esecuzioni hanno prodotto byte identici per il rapporto. Nessuna esecuzione PixInsight o chiusura scientifica.

- [Precedente prova con la WCS locale e le stesse soglie](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/394a85917c958ae79872ce80ab9bb9d4f7416de5/docs/project/bkl046-acs-ngc288-independent-gaia-anchor-screen-20261207)
