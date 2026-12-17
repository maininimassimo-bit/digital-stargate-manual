# BKL-046 · Incertezza di ampiezza per profili di prova MUSE

Le 684 valutazioni del continuo NGC 1850 sono state riprodotte e affiancate da un adattamento con continuo affine e un profilo gaussiano fisso di FWHM 3,2 Å, al centro di ciascuna finestra riservata. Per ogni ampiezza la stima AR(1) e quella della covarianza spaziale usano aperture disgiunte nelle due finestre rosse, senza riadattamento sulle finestre della verifica.

| Apertura | Escursioni oltre 1,96 sigma con STAT | Covarianza spaziale | Spaziale e AR(1) |
| --- | ---: | ---: | ---: |
| 1×1 | 30/228 | 24/228 | 19/228 |
| 3×3 | 45/228 | 19/228 | 15/228 |
| 5×5 | 43/228 | 22/228 | 14/228 |

Nel 5×5 il 95º percentile del valore assoluto standardizzato scende da 3,11 a 2,16. Le finestre possono contenere segnale reale o residui del cielo. Le aperture e i prodotti possono essere dipendenti. Le frazioni di escursione sono diagnostiche e il criterio NOISE_FLUX/3 resta aperto.

Eseguire `verifica.py` con runtime NumPy/Astropy, directory dei ritagli NGC 1850, protocollo dei ritagli del commit `d39a4afeedd4c073d132c8856334dc063224af9f`, directory degli artefatti del commit `1c4a5592910741357a3d42c8bd80a28b3047e9f6`, `protocollo.json` e nuovo rapporto. Le repliche sono identiche.