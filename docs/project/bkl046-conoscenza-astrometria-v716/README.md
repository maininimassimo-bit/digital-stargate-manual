# BKL-046 · Originali su registrazione e astrometria v716

Il lotto ripristina 31 rapporti della conoscenza storica v1.146. Le impronte sono verificate contro la capsula e l'inventario v590. Sono stati esaminati gli esiti e i limiti, compresi i casi in cui l'applicazione conserva uno stato precedente o completa una fase senza aver prodotto un risultato scientificamente utilizzabile. I JSON riportano evidenze e valutazioni del progetto. [Impronte](impronte.json)

| Ordinali | Evidenza preservata | Limite |
| --- | --- | --- |
| 0–4 | Dipendenze di FFTRegistration, interpolazione, persistenza, geometrie sintetiche e ciclo di elaborazione | L'accordo numerico circoscritto lascia aperti flusso, PSF, covarianza e comportamento su scene astronomiche. |
| 6–15, 17–18 | SNR e fondo, AlignByCoordinates, astrometria, verifica Gaia, generatore di scene e rapporto fra residuo PSF ed errore di posizione | Alcune prove usano controlli sostitutivi, dati sintetici o campioni di sviluppo. Le riconciliazioni documentali hanno un perimetro nominato. |
| 19–26, 28–33 | Cataloghi, rendering, coordinate a zero, dialoghi, stato riutilizzato e scambio CSV | Sono conservati i casi in cui risultati precedenti persistono dopo un errore o una modifica. Restano aperte portabilità, accuratezza indipendente e rappresentatività scientifica. |

Per riprodurre le copie eseguire estrai.py con la capsula, l'inventario e una directory vuota. Nessuna prova nativa nuova e nessuna chiusura scientifica. [Lotto v715](../bkl046-conoscenza-operatori-immagine-v715/README.md)