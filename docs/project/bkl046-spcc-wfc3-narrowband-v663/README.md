# BKL-046 — Gaia XP e STIS con i filtri narrowband WFC3

La prova v663 usa le curve calibrate F502N, F656N e F673N di UVIS1 e UVIS2 distribuite da STScI all'epoca di riferimento del 26 giugno 2009. Le curve e le impronte delle sei tabelle sono fissate nel riscontro. Per ciascuna delle nove sorgenti già selezionate si integra il flusso Gaia XP e STIS sulla stessa curva, con peso proporzionale alla lunghezza d'onda. Nessun aggiustamento di scala. [Tabelle di trasmissione STScI](https://www.stsci.edu/hst/instrumentation/wfc3/performance/throughputs)

| Filtro o rapporto | Scarto assoluto mediano, UVIS1 | Massimo assoluto, UVIS1 |
| --- | ---: | ---: |
| F502N | 0,62% | 19,22% |
| F656N | 6,35% | 24,92% |
| F673N | 0,47% | 7,12% |
| F502N / F656N | 5,12% | 27,30% |
| F673N / F656N | 4,68% | 20,13% |

UVIS2 riproduce gli stessi ordini di scarto. Passando dalla griglia Gaia standard alla ricostruzione delle basi ogni 0,2 nm, il cambiamento massimo relativo delle integrazioni è 0,37%, osservato per F656N. Il programma registra tutti i 54 confronti di filtro e i 36 rapporti. Due esecuzioni hanno prodotto lo stesso JSON.

Il limite superiore iniziale di 1020 nm è stato abbassato a 1019,6 nm dopo il controllo di copertura STIS, prima di produrre i confronti. Insieme al limite inferiore di 336 nm definisce il dominio comune senza extrapolazione. Al massimo 1,36 × 10⁻⁵ del peso geometrico λT cade fuori dal dominio. Questo valore non misura il flusso mancante di una sorgente.

I risultati sono proiezioni di spettri con risoluzioni diverse attraverso curve pubblicate. Restano da verificare conteggi WFC3 osservati, indipendenza della scala di calibrazione, risposta Gaia per sorgente, trasferimento a PixInsight e soglie di accettazione. Lo ZIP STScI, i FITS e i dati Gaia rimangono nello storage.