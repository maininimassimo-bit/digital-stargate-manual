# BKL-046 · Incertezza formale dei rapporti narrowband UVIS

Il confronto precedente v663 ha misurato l'effetto del campionamento sui flussi. Qui la stessa coorte di nove sorgenti Gaia/NGSL viene proiettata con le sei curve di trasmissione UVIS fissate e le covarianze restituite da GaiaXPy 2.1.2, 2.1.5 e 2.2.0. Si usa il dominio comune 336–1019,6 nm senza estrapolazione. I 54 flussi centrali relativi a STIS sulla griglia standard riproducono v663 con scarto relativo massimo 1,55 × 10⁻¹⁵.

| Rapporto di flusso | Deviazione standard formale 2.1.x / 2.2.0 | Sola diagonale / covarianza completa 2.2.0 | Senza covarianza fra filtri / modello completo 2.2.0 |
| --- | ---: | ---: | ---: |
| F502N/F656N | differenza relativa < 1,7 × 10⁻⁸ | 0,671–0,765 | differenza relativa < 4,9 × 10⁻⁶ |
| F673N/F656N | differenza relativa < 1,0 × 10⁻⁸ | 0,777–0,866 | 1,021–1,048 |

Gli intervalli coprono 18 proiezioni per rapporto, nove sorgenti su due CCD. La propagazione è lineare sul logaritmo del rapporto. Per F673N/F656N la covarianza entro ciascun filtro è determinante. Trascurare solo quella fra filtri produce invece una lieve sovrastima su questo campione. Il difetto globale delle 2.1.x ha un effetto trascurabile su questi specifici rapporti, entro il metodo dichiarato. I risultati precedenti sulle bande più larghe restano distinti.

Le due esecuzioni hanno prodotto lo stesso rapporto. Rimangono da verificare la risposta strumentale Gaia per sorgente, l'osservazione WFC3 scientifica, la calibrazione indipendente, le soglie applicabili e il trasferimento nativo a PixInsight.

[Riscontro numerico](riscontro.json) · [Verificatore](verifica.py) · [Coorte GaiaXPy a tre versioni](../bkl046-gaiaxpy-api-coorte-ngsl-20261204/README.md)