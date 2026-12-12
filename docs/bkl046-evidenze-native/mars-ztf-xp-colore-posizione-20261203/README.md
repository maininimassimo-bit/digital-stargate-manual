# BKL-046 · ZTF e Gaia XP, sensibilità al colore e alla posizione

Questo aggiornamento del file di conoscenza misura quanto cambiano i residui fotometrici prima di qualsiasi correzione MARS. Usa gli stessi 255 riferimenti Gaia XP per Orion e 311 per M20. Confronta quattro modelli in log flusso, addestrati fuori dai quadranti o dalle strisce usate per la verifica. Le variabili sono la lunghezza d'onda efficace e la posizione discretizzata nei 16 settori. Lo stesso schema si applica al catalogo PSF e alle aperture di 3 e 7 pixel.

Su Orion, con aperture di 7 pixel e quadranti esclusi, il 90º percentile assoluto scende dal 2,09% all'1,82% aggiungendo la posizione. Il solo colore lo porta al 2,29%. Il modello di posizione migliora entrambi i controlli per strisce con questa apertura. La stessa estensione spaziale peggiora il percentile PSF sui quadranti, dal 3,14% al 4,15%.

Su M20, con aperture di 7 pixel, il 90º percentile scende dal 10,85% al 7,81% sulle strisce lungo y, ma sale dal 10,76% all'11,30% sulle strisce lungo x. Con aperture di 3 pixel, l'aggiunta della posizione peggiora il risultato sui quadranti dal 9,57% al 10,96%. Questi risultati dipendono dal campo, dal metodo e dal blocco escluso. Il modello lineare non fornisce una correzione trasferibile fra le pose.

Il futuro confronto MARS deve conservare una copia di riferimento per ciascuna posa e confrontarla a scala fissa. Il test esamina errori predittivi entro le singole esposizioni e non attesta un modello atmosferico, una stima causale o l'efficacia di MARS. Riproduzione byte per byte con verifica.py, rapporto Gaia XP originale, directory delle dipendenze, protocollo.json e un nuovo output. [Controllo precedente per blocchi spaziali](../mars-ztf-xp-blocchi-spaziali-20261203/README.md)
