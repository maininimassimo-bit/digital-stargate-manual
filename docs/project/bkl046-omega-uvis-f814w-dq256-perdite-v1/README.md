# BKL-046 · Disposizione dei tre casi persi nel replay di Omega Centauri

Il confronto ha riprodotto esattamente i tre rapporti fotometrici, con i DQ d'archivio e con le due maschere ricalcolate sulla WCS d'archivio. I tre casi misurati inizialmente, tutti sulla posa idva07osq, scendono sotto i 428 pixel comuni richiesti in entrambi i replay. Il bit 256 nel riferimento limita la perdita di supporto e tutti e tre conservano comunque pixel esclusi nel nucleo e nella traccia.

Le celle riportano pixel comuni, pixel del nucleo esclusi e pixel della traccia esclusi. Nucleo e traccia possono sovrapporsi.

| Gaia DR3 | DQ d'archivio | Ricalcolo con 0 | Ricalcolo con 256 |
| --- | ---: | ---: | ---: |
| 6083701744641139456 | 430 / 0 / 0 | 301 / 25 / 54 | 363 / 2 / 6 |
| 6083701813360614528 | 431 / 0 / 0 | 333 / 24 / 43 | 381 / 4 / 5 |
| 6083702088238634880 | 431 / 0 / 0 | 353 / 18 / 40 | 385 / 3 / 10 |

Nel caso che rispettava il limite fotometrico del 5%, Gaia DR3 6083702088238634880, il supporto comune passa da 431 a 353 pixel nel controllo e a 385 con il bit 256. Gli altri bit DQ, le maschere brevi e l'idoneità numerica sono identici, per cui il cambio di supporto è attribuibile al solo flag 4096 sulla posa lunga in questo replay. L'origine fisica delle flag resta aperta e il confronto è condizionato al disallineamento delle WCS d'archivio. Il risultato non promuove alcun criterio scientifico.

[Riscontro dei due replay](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/ccd4a33d9499aed4d4a23bf22033825894fd0ff6)
