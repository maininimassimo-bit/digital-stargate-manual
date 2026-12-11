# BKL-046 · Iniezioni di fondo derivate da due esposizioni DECam osservate

Le due forme provengono dal residuo RAW calibrato meno InstCal riscalato delle esposizioni 728257 e 819787 su Orione. Per ogni forma sono usati 402 punti comuni. Cinque centri del reticolo cadono fuori dall'inviluppo dei campioni e usano il vicino più prossimo. Dopo aver sottratto il termine quadratico, le forme sono iniettate nella stessa immagine pilota a RMS di 100 ADU. Il rapporto conserva le impronte delle quattro matrici Float32 derivate.

| Stimatore | RMS residuo sulle due forme | Recupero della sorgente, sigma 192 px |
|---|---:|---:|
| Piano robusto | 99,7–100,8% | 100,0% |
| Quadratica robusta | 100,9–106,7% | 98,5–99,0% |
| Mediane con sfocatura di 128 px | 7,6–11,4% | 27,9–28,0% |
| Mediane con sfocatura di 512 px | 52,6–60,6% | 93,2% |

La sorgente a sigma 4 px è recuperata al 100,0% agli arrotondamenti riportati. Il vantaggio della quadratica sul gradiente analitico non si trasferisce a queste forme, dalle quali il termine quadratico era stato rimosso per protocollo. La sfocatura di 128 px continua a sottrarre circa il 72% della sorgente estesa. Le forme sono costruite da residui osservati che possono contenere componenti celesti e strumentali. Non sono una stima del vero fondo della scena pilota. [Confronto con il gradiente analitico](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/3d3b17c368cc6f16fffd76f94acbd303739a5a49)

Il ricalcolo riproduce le impronte e i risultati. Si tratta di un controllo offline. Nessun modello MGC nativo è stato prodotto o valutato.
