# BKL-046 · Incertezza del flusso stellare F656N in NGC 1850 v699

Il test NOISE_FLUX misura la ripetibilità del flusso sulle stelle nelle pose WFC3/UVIS2 F656N. Estende ai flussi stellari il lavoro precedente sui residui d'apertura lontano da stelle brillanti. Gli ingressi sono tre FLC della stessa visita del 22 ottobre 2015 e un FLT del 2010. Si usa la terza esposizione del 2015 come riferimento comune.

Le posizioni Gaia vengono propagate alle singole date. Si usa la selezione G 14–20, RUWE ≤1,4 e nessuna sorgente di catalogo entro 0,7″ fino a 2,5 magnitudini più debole. Il flusso usa il centroide locale, un fondo piano tra 7 e 10 pixel e la mappa di area UVIS2 applicata a SCI ed ERR. Il nucleo richiede DQ zero, il fondo almeno l'80% dei pixel validi, e il segnale supera 12 volte la stima diagonale. La varianza propaga i pesi del piano di fondo e i campioni in apertura senza ricampionare le immagini. [Calibrazione UVIS e pixel area map](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps)

Nella griglia del detector da 96 pixel, blocchi distinti sono assegnati alla stima dello zero point relativo, alla calibrazione del moltiplicatore del 95% nominale e alla verifica. I rapporti di flusso sono misurati in logaritmi e normalizzati dalla deviazione diagonale propagata.

| Confronto con la terza posa 2015, raggio 3 px | Stelle di verifica | Intervallo diagonale ±1,96σ | Intervallo calibrato localmente | Moltiplicatore locale |
| --- | ---: | ---: | ---: | ---: |
| 2015-a, 900 s | 38 | 31/38 (81,6%) | 38/38 (100%) | 7,20 |
| 2015-b, 1050 s | 37 | 28/37 (75,7%) | 36/37 (97,3%) | 7,57 |

Scambiando i due moltiplicatori si osserva la stessa copertura in questo campione. Entrambi i confronti condividono la posa di riferimento e la stessa visita, quindi il test di scambio è un controllo di coerenza locale. Il guadagno di copertura costa intervalli molto più larghi. I blocchi riducono la condivisione locale, mentre differenze di calibrazione comuni alla posa possono correlare le misure.

A cinque pixel, i due confronti 2015 hanno solo 7 e 10 sorgenti comuni ammissibili. Il confronto 2010/2015 ne ha 23 a tre pixel e 4 a cinque pixel, suddivise fra stima, calibrazione e verifica. Questi casi non raggiungono il minimo di 20 sorgenti in ciascun gruppo e restano nel rapporto come campioni insufficienti. Il FLT 2010 e le FLC 2015 differiscono per configurazione di acquisizione e trattamento CTE. Il confronto non costituisce un test indipendente fra epoche né una validazione generale della copertura.

Eseguire misura-flussi.py con la radice dell'archivio BKL-046 e il percorso dei pacchetti Python NumPy e Astropy. Gli ingressi su H: e la mappa di area sono verificati da SHA-256. Due esecuzioni hanno prodotto JSON identici. Nessuna prova nativa PixInsight e nessuna chiusura scientifica BKL-046.
