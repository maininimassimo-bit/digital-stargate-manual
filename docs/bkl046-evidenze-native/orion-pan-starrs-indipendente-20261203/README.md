# BKL-046 · Pan-STARRS1 r come terzo riferimento per Orion

Il servizio MAST ha restituito due esposizioni singole r in comune fra il centro e la zona [2,0], MJD di catalogo 55573.28808 e 55910.41125. Per il centro è disponibile anche lo stack. Il fascicolo operativo conserva i quindici ritagli FITS e le cinque maschere originali. Il codice verifica impronte, filtro, epoca, coerenza WCS delle mappe e peso finito e positivo nei quattro vicini del campionamento bilineare. Le sole maschere ammesse sono quelle intere originali con valore zero.

| Regione e prodotto | Punti dopo maschere, peso e Gaia | Sottotessere con almeno otto punti |
| --- | ---: | ---: |
| Centro · 55573.28808 | 143 | 6 |
| Periferia [2,0] · 55573.28808 | 279 | 13 |
| Centro · 55910.41125 | 346 | 16 |
| Periferia [2,0] · 55910.41125 | 334 | 16 |
| Centro · stack | 400 | 16 |

I ritagli delle maschere restituiti dal servizio hanno valori NaN in posizioni che nella maschera nativa hanno flag zero. L'analisi usa quindi i flag originali, riallineati al ritaglio con il WCS e verificati sulle posizioni confrontabili. Il JSON conserva le impronte, gli scarti dal traslato intero, i conteggi e i valori sul reticolo già usato per Orion.

La prima esposizione non raggiunge al centro la soglia già usata di otto sottotessere. La seconda è idonea per calcolare il supporto comune con DECam e SkyMapper, che resta da misurare punto per punto. Lo stack resta un riscontro centrale e usa più epoche. Nessuna prova nativa o chiusura scientifica.

[Servizio ritagli FITS Pan-STARRS1](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812251/PS1%2BImage%2BCutout%2BService) · [Maschere Pan-STARRS1](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812349/PS1%2BMask%2BImage)

