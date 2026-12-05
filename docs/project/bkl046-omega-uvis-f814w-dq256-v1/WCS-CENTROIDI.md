# BKL-046 · Errore relativo delle WCS lunghe in Omega Centauri

Il confronto usa gli stessi identificativi Gaia FPR su entrambe le esposizioni e solo tessere tenute da parte su entrambi i frame. Su ogni chip tenta 768 associazioni, senza consultare le maschere. Una posizione è ammessa quando il centroide rispetta il criterio DQ del misuratore e cade entro un pixel dalla previsione registrata in entrambe le pose. Queste condizioni delimitano il campione e i risultati riportati.

| Chip | Coppie misurate | P90, WCS d'archivio | P90, trasformazioni FPR | Entro 0,75 px, FPR |
| --- | ---: | ---: | ---: | ---: |
| 1 | 435 | 3,359 px | 0,553 px | 433 |
| 2 | 431 | 2,740 px | 0,268 px | 431 |

I centroidi misurati confermano il disallineamento indicato dalla griglia teorica. I FITS archivio rimangono intatti. La registrazione FPR è applicata qui come trasformazione numerica fuori dai FITS. Il confronto sulle maschere usa per entrambi i rami le WCS d'archivio, quindi l'esito di quel confronto va riportato insieme a questo limite. La qualifica di eventuali copie FITS con WCS aggiornate richiede una verifica separata dopo la serializzazione.

