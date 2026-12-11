# BKL-046 — Scie sature e supporto breve nei campi ACS10775

Tutti i dieci FLC del censimento ACS/WFC F606W sono letti tramite intervalli vincolati per ETag, lunghezza e SHA-256. Per ciascun campo il programma esamina entrambi i chip delle quattro pose più lunghe. Conserva le componenti DQ full well a quattro vicini con estensione verticale di almeno cinque pixel. Una scia con altri flag oltre a 256 e 64 non passa alla proiezione nella posa breve.

Il massimo locale nella posa breve è cercato attorno alla posizione proiettata con le WCS originali. Si contano separatamente i pixel validi entro 3 e 10 pixel dal massimo. Una ricorrenza indica due proiezioni da pose lunghe differenti i cui massimi brevi cadono entro due pixel sullo stesso chip. Il conteggio riguarda coppie di osservazioni e può ripetere lo stesso oggetto.

| Campo | Componenti lunghe | Scie con flag misti | Nuclei brevi puliti a 3 px | Aperture brevi pulite a 10 px | Coppie di proiezioni ricorrenti |
|---|---:|---:|---:|---:|---:|
| NGC6397 | 486 | 365 | 0 | 0 | 0 |
| NGC7078 | 4022 | 3196 | 0 | 0 | 0 |

Il test delimita la copertura e il supporto. La WCS e il massimo locale non forniscono da soli un'identità astrometrica indipendente in un campo affollato. Ogni campo ha una sola posa alla durata minima. Servono un secondo riferimento qualificato e il controllo di identità prima di valutare la ricomposizione. Nessuna fotometria ricostruita o esecuzione nativa. Nessuna chiusura scientifica.

La replica offline usa gli intervalli conservati su H:, il manifest dei dieci FLC e il lettore già qualificato per il dossier precedente, entrambi fissati per SHA-256. [Inventario delle esposizioni](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/ecfb498959d4689db0758569a3df7e2ea402e119/docs/project/bkl046-acs10775-candidate-confirmatory-fields-v1)
