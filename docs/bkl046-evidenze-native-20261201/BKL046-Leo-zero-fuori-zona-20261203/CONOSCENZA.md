# BKL-046 · Calibrazione cromatica fuori zona nel Tripletto del Leone

Le 50 stelle comuni alle tre pose sono divise in quattro quadranti usando solo le coordinate sul sensore della prima posa, con gruppi da 12 o 13 stelle. Per ogni quadrante si stima lo zero oppure pendenza e zero sulle stelle degli altri tre quadranti e sulla sola prima posa. Si applicano i coefficienti alle stelle escluse in tutte le pose. Il controllo riproduce il risultato già pubblicato con il modello M51 fisso prima di confrontare le varianti.

| Modello bilineare | P90 nelle pose 1 / 2 / 3 (mag) | Scarto mediano nelle pose 1 / 2 / 3 (mag) |
| --- | ---: | ---: |
| M51 fisso | 0,101 / 0,133 / 0,105 | +0,034 / +0,024 / +0,029 |
| Leo, solo zero | 0,093 / 0,108 / 0,098 | +0,001 / −0,011 / −0,006 |
| Leo, pendenza e zero | 0,088 / 0,112 / 0,096 | +0,005 / −0,002 / −0,001 |

Gli aggiustamenti dello zero bilineare stimati nelle quattro ripartizioni sono fra +0,031 e +0,041 mag. Il solo zero riduce gran parte dello scarto mediano e il P90 in tutte e tre le pose. Ristimare anche la pendenza migliora il P90 in due pose e lo peggiora nella seconda. I risultati aggregano predizioni fuori zona e le ripartizioni condividono parte delle stelle di stima. [Trasferimento BP−RP con M51 fisso](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/978d4be9ca147498e2e7ce3e6562b9b368834684)

L'asse FILTER_COLOR/3 resta aperto. Il controllo usa un riferimento a banda larga nella stessa notte e non identifica il meccanismo dello scarto. Servono ancora acquisizioni in altre notti e una risposta ottica misurata per l'intero sistema. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages` e un nuovo `--output` e verifica i rapporti e il catalogo BP−RP tramite SHA-256.
