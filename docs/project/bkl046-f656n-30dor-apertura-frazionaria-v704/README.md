# BKL-046 · Integrazione frazionaria delle aperture F656N v704

Il controllo riproduce i 94 residui originali di ciascuna coppia di visite 30 Doradus entro 1e-12 in log-flusso. Confronta poi il metodo che include i pixel per centro con un metodo che pesa ogni pixel per la frazione di area dentro lo stesso cerchio da tre pixel. Usa le stesse coordinate, gli stessi SCI/ERR già corretti per l'area, lo stesso anello e la stessa stima piana del fondo. La quadratura di bordo usa una griglia 32 × 32 e l'area del cerchio è riprodotta con scarto relativo massimo 0,131%.

Il confronto è su supporto comune. Si preservano le esclusioni dovute a pixel ulteriori di bordo con DQ o valori invalidi. Per ogni metodo lo zero point è stimato sul corrispondente insieme di sorgenti dei blocchi di stima, che è uguale fra i due metodi. Le calibrazioni v700 degli intervalli non sono trasferite a questa diversa geometria.

| Visite di ottobre 2009 | Stelle comuni in verifica | Copertura diagonale intera → frazionaria | Mediana assoluta log-flusso | P90 assoluto log-flusso |
| --- | ---: | ---: | ---: | ---: |
| 20 / 27 | 87 | 35/87 → 42/87 | 0,0534 → 0,0441 | 0,393 → 0,377 |
| 22 / 26 | 89 | 47/89 → 52/89 | 0,0380 → 0,0374 | 0,264 → 0,265 |

La copertura migliora ma resta sotto il 60%. I casi con residuo assoluto oltre 0,20 in log-flusso passano da 21 a 20 e da 12 a 12. Il P90 dei residui normalizzati dall'ERR cresce in entrambe le coppie, nonostante il modesto miglioramento della copertura al centro della distribuzione. L'inclusione al bordo può contribuire alla dispersione, ma da sola non rende compatibili gli intervalli diagonali con le osservazioni. Restano aperti profili di sorgente, fondi strutturati, registrazione e altri effetti per posa. Il modello frazionario approssima ogni pixel come uniforme.

## Riproduzione

Passare ad apertura.py la radice dell'archivio BKL-046 e il percorso dei pacchetti Python NumPy, Astropy e SciPy. I rapporti, i FITS e i dati Gaia di v702 sono fissati da SHA-256. Due esecuzioni hanno prodotto JSON identici. Nessuna prova nativa PixInsight e nessuna chiusura scientifica BKL-046. [Protocollo v702](../bkl046-f656n-verifica-visite-30dor-v702/README.md)
