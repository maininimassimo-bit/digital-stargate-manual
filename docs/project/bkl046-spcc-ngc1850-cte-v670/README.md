# BKL-046 · NGC 1850 · Limiti del modello CTE WFC3/UVIS

Sulle tre pose GO-11923 del 14 luglio 2010 nessuna delle nove misure a 3 pixel ricade contemporaneamente negli intervalli tabulati del fondo e del flusso usati per questo confronto. Il modello empirico STScI non consente quindi di stimare il contributo differenziale della CTE ai rapporti F502N/F656N e F673N/F656N con questi dati. Le misure fotometriche restano quelle di v669.

## Verifica riproducibile

- Le pose F502N, F656N e F673N hanno RAW e FLT con area scientifica 1024 × 1024 su UVIS2, amplificatore C, senza colonne seriali di overscan nei RAW esaminati. I FLT riportano PCTECORR=OMIT e PCTETAB=N/A. Il manuale STScI descrive un percorso separato per i subarray senza overscan.
- Il controllo ripete le nove misure d'apertura v667. Divide i conteggi FLT per PHTRATIO, usa il pixel flat e il dark dei file di riferimento della visita e stima il fondo locale prima del flat dall'anello a 6–9 pixel. L'alternativa DARKTIME produce la stessa esclusione del dominio. I fondi stimati negativi indicano il limite di questa ricostruzione locale del fondo a bassi conteggi.
- Le due stelle meno luminose hanno segnali da 1.274 a 11.343 elettroni e fondi stimati sotto il limite o tra intervalli tabulati. La più luminosa supera 46.500 elettroni in ciascun filtro, oltre il limite di circa 25.000. Anche l'eventuale trasferibilità del modello F502N a F656N e F673N va verificata.
- Per la stella più debole i residui v669 a 3 pixel sono +17,39% e +11,94%. Per spiegarli interamente con perdita nella sola F656N, servirebbero rispettivamente perdite del 14,81% e del 10,67%, assumendo nullo l'effetto sul numeratore. Sono soglie condizionali ricavate dai rapporti, senza attribuzione causale. Il controllo non applica una correzione.
- Due esecuzioni su DSG-Shared hanno restituito lo stesso JSON. Il protocollo contiene le impronte delle pose indirettamente tramite la ricevuta v667, dei prefissi RAW e dei riferimenti di calibrazione. Gli input di archivio restano su H. Nessuna prova PixInsight è partita e nessun criterio scientifico è stato chiuso.

## Fonti e seguito

[Monitoraggio CTE WFC3/UVIS 2009–2024](https://arxiv.org/html/2602.07133v1) · [Modello a livello di pixel e limite dei subarray](https://hst-docs.stsci.edu/wfc3dhb/chapter-6-wfc3-uvis-charge-transfer-efficiency-cte/6-4-the-pixel-based-model) · [Passaggi di calibrazione UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps)

Per distinguere la CTE dagli altri effetti sui rapporti serve una stima indipendente della risposta al trasferimento di carica. Il manuale STScI indica hst1pass per la fotometria PSF. Occorre verificarne separatamente l'applicabilità a questa geometria e ai tre filtri, oppure trovare esposizioni comparabili che pongano le stesse sorgenti a distanze diverse dall'amplificatore.
