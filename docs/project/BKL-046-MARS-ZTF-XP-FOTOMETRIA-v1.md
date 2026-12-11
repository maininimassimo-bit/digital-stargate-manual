# BKL-046 · Riscontro fotometrico esterno Gaia XP per ZTF r

Sono stati acquisiti e verificati i 567 spettri BP/RP campionati del campione Gaia DR3 associato alle due esposizioni ZTF r. Per il confronto si usano le 566 stelle con aperture e anelli di fondo completi nei criteri del [riscontro PSF](BKL-046-MARS-ZTF-SPFC-PSFCAT-v1.md). Ogni spettro è integrato in fotoni sulla curva relativa SVO Palomar/ZTF.r. Le scale sono stimate separatamente per campo e metodo con la mediana logaritmica del rapporto fra DN/s e flusso sintetico, sull'altra metà dei 16 settori a scacchiera rispetto a quella valutata. [Gaia@AIP](https://gaia.aip.de/metadata/gaiadr3/xp_sampled_mean_spectrum/) · [Profilo SVO](https://svo2.cab.inta-csic.es/theory/fps/index.php?id=Palomar%2FZTF.r)

| Campo | Metodo | Mediana dello scarto assoluto | 90º percentile assoluto |
| --- | --- | ---: | ---: |
| Orion (255 stelle) | Apertura 3 px | 1,02% | 2,92% |
| Orion (255 stelle) | Apertura 7 px | 0,63% | 1,94% |
| Orion (255 stelle) | PSF ZTF | 1,02% | 3,07% |
| M20 (311 stelle) | Apertura 3 px | 3,92% | 8,13% |
| M20 (311 stelle) | Apertura 7 px | 4,47% | 9,95% |
| M20 (311 stelle) | PSF ZTF | 4,69% | 9,21% |

Aumentare il raggio migliora il riscontro in Orion e peggiora gli errori relativi in M20. Le due pose hanno masse d'aria e densità di sorgenti diverse. Il calcolo non attribuisce lo scarto a una causa specifica, non usa una trasmissione atmosferica per posa e non stima un punto zero assoluto. Esprime la fotometria stellare relativa per le due pose e per la curva candidata. La prova del fondo diffuso e l'effetto di MARS restano da misurare.

Nel confronto con e senza MARS la scala deve essere fissata sul riferimento e riutilizzata per l'uscita corrispondente. Il controllo sintetico rileva un aumento uniforme del 2% e un aumento del 5% su una sola metà dei settori. Ristimando la scala per la seconda elaborazione, l'aumento uniforme del 2% scompare.

Il fascicolo interno BKL046-MARS-ZTF-XP-fotometria-v1.zip, SHA-256 `33d9fe78a44b50606f24890d3bb429414a28480441aff1b1ae593e30b2bdff09`, conserva dati TAP, query, misure e programmi. I due risultati sono stati rigenerati e confrontati byte per byte sullo storage di progetto. PixInsight è rimasto chiuso e non è stata richiesta alcuna ammissione.
