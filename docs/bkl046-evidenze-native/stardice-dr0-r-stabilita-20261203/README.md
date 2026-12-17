# BKL-046 · Stabilità del modello StarDICE r nel dominio comune

Si riusano le 26 pose conformi del 5 settembre, con la stessa regressione robusta e le stesse due aperture. I residui sono calcolati solo sulle pose di verifica all'interno dell'intervallo di massa d'aria del gruppo di stima. [Rapporto delle misure](../stardice-dr0-r-settembre-20261203/README.md)

| Pose di stima | Verifica nel dominio comune | Residuo mediano a 14,3 px, costante → lineare (mag) | Residuo mediano a 19,6 px, costante → lineare (mag) |
| --- | ---: | ---: | ---: |
| Ranghi pari | 12/16 | 0,0242 → 0,0148 | 0,0238 → 0,0143 |
| Ranghi dispari | 9/10 | 0,0248 → 0,0121 | 0,0194 → 0,0228 |
| Prima o seconda metà per ID di esposizione | 0/13 in entrambi i versi | — | — |

A 14,3 px il modello migliora il residuo in entrambi i versi della partizione alternata. A 19,6 px il risultato dipende dalla partizione. Le due metà temporali non hanno massa d'aria in comune. La differenza fra magnitudini nelle due aperture, sulla stessa posa, non beneficia in modo consistente del trend. La serie non permette di isolare e convalidare un coefficiente atmosferico trasferibile.

Per riprodurre, passare al verificatore il rapporto della notte completa e un nuovo output. Due esecuzioni hanno prodotto byte identici. Nessuna prova nativa o chiusura scientifica.
