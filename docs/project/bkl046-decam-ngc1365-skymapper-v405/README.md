# BKL-046 — Verifica fotometrica esterna su NGC1365 v405

Le quattro interrogazioni SkyMapper DR4 restituiscono 153 sorgenti. I criteri di catalogo e disambiguazione ne conservano 151. Su N4, N12, S4 e S12, rispettivamente 36, 20, 29 e 37 stelle passano le misure di apertura su tutte le sei pose. Le stesse 122 stelle sono usate per ogni RMS. Nessuna stella di NGC1365 entra nella stima degli offset.

Si verifica il trasferimento da NGC1291 e NGC253 separatamente. La tabella riporta RMS grezzo e RMS dopo la correzione primaria, che usa il termine MAGZERO meno 2,5 log10 del tempo di posa. Tutti i termini concordano con MAGZPT entro 0,001 mag. Nel JSON sono inclusi anche il trasferimento senza variazione del punto zero e quello con MAGZERO senza la normalizzazione temporale.

| Posa g | Misura | Grezzo (mag) | Da NGC1291 (mag) | Da NGC253 (mag) |
| --- | --- | ---: | ---: | ---: |
| 1162304 | g | 0,568 | 0,149 | 0,140 |
| 1162304 | r | 0,075 | 0,136 | 0,107 |
| 1162304 | g−r | 0,569 | 0,258 | 0,162 |
| 1163250 | g | 0,845 | 0,120 | 0,194 |
| 1163250 | r | 0,074 | 0,157 | 0,125 |
| 1163250 | g−r | 0,839 | 0,213 | 0,165 |
| 1168157 | g | 0,699 | 0,213 | 0,118 |
| 1168157 | r | 0,075 | 0,084 | 0,073 |
| 1168157 | g−r | 0,724 | 0,271 | 0,159 |

Il modello primario migliora g e il colore per entrambe le origini in tutte e tre le visite. In r peggiora cinque confronti su sei rispetto al grezzo. Nessun metodo supera il criterio congiunto fissato. Le pose provengono da un altro campo e programma di osservazione, con lo stesso strumento e catalogo delle pose donatrici. Le tre visite ripetono le stesse stelle. Non si può attribuire il risultato a una singola differenza di calibrazione. La replica è identica. Zero chiusure scientifiche.

[SkyMapper DR4](https://arxiv.org/abs/2402.02015)
