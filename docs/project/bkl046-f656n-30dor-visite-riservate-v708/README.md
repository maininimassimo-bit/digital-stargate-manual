# BKL-046 · Fotometria F656N su esposizioni riservate di 30 Doradus v708

La prova replica il confronto v707 su quattro esposizioni WFC3/UVIS2 FLC del programma HST 11360 del 25 ottobre 2009, tutte disgiunte dalle quattro esposizioni analizzate in v707. Le coppie consecutive sono state fissate in ordine cronologico prima di leggere i pixel. Il manifesto riporta URL, dimensioni e SHA-256 dei FITS integri archiviati su H:. Il codice verifica programma, data, filtro, identità, dimensioni e impronta delle esposizioni. [Archivio HST MAST](https://archive.stsci.edu/missions-and-data/hst) · [Manifesto](ingressi.json)

Si conservano il catalogo Gaia, le maschere DQ, la mappa di area, il fondo anulare e il raggio di tre pixel. Le forme di Gauss e Moffat si stimano per esposizione su un gruppo spaziale separato. Lo zero point di ciascun metodo si stima su un secondo gruppo. Il terzo gruppo fornisce il campione comune di verifica. [Protocollo](protocollo.json) · [Metodo v707](../bkl046-f656n-30dor-profilo-stellare-v707/README.md)

| Coppia UTC | Sorgenti per il profilo / zero point / verifica | P90 apertura / Gauss / Moffat | Copertura apertura / Gauss / Moffat |
| --- | ---: | ---: | ---: |
| 00:10 e 14:15 | 62 / 118 / 92 | 0,318 / 0,151 / 0,155 | 41 / 54 / 55 su 92 |
| 17:39 e 21:00 | 60 / 104 / 101 | 0,277 / 0,145 / 0,132 | 52 / 67 / 65 su 101 |

Il P90 degli scarti assoluti di log flusso cala del 48–53% per entrambi i profili nelle due coppie, con intervalli mediani più stretti. La copertura osservata resta fra il 59% e il 66% per i profili, contro il 95% nominale. Le due coppie condividono 76 stelle di verifica, quindi i conteggi restano separati. La replica usa nuovi fotogrammi dello stesso campo, e la propagazione della varianza è condizionata al profilo e al centro stimati. Restano aperti il trasferimento ad altri campi, la calibrazione del flusso assoluto e il modello d'incertezza. [Riscontro](riscontro.json)

Per il replay passare a verifica.py la radice dell'archivio BKL-046 e il percorso dei pacchetti Python. Il runtime usato è Python 3.12.14 con NumPy 2.3.5, SciPy 1.16.3 e Astropy 7.2.0. Due esecuzioni con OPENBLAS_NUM_THREADS=1 hanno prodotto lo stesso JSON. Nessuna prova nativa e nessuna chiusura scientifica.