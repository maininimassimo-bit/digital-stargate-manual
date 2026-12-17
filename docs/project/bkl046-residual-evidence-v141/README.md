# BKL-046 · Controllo del bias da maschere di pixel caldi

Il test usa le finestre 7×7 pulite di 405 stelle di verifica nella posa LMC del 2009. Da ciascuna delle cinque pose del 2026 ricava per chip maschere realmente osservate, con il solo bit DQ 16 nella finestra. A ogni stella pulita assegna una maschera dello stesso chip con una regola SHA-256 fissata. I valori SCI restano quelli osservati. La misura confronta l'esclusione diretta dei pixel segnalati con l'esclusione simmetrica del pixel opposto. Entrambe richiedono il nucleo 3×3 pulito e almeno 35 pixel utili.

| Metodo | Finestre utilizzabili su 2.025 | Scarti >0,10 px sulle 1.322 finestre comuni | Scarti >0,25 px nelle finestre utilizzabili |
|---|---:|---:|---:|
| Esclusione diretta | 1.325 | 11 | 0 |
| Esclusione simmetrica | 1.322 | 14 | 0 |

A supporto comune la variante simmetrica riduce il P90 in tutti i dieci gruppi posa–chip. I P90 per gruppo sono 0,048–0,068 px per l'esclusione diretta e 0,036–0,054 px per quella simmetrica. I conteggi oltre 0,10 px mostrano che la coda non migliora allo stesso modo.

Le maschere sono osservate. La loro assegnazione alle stelle del 2009 è un controllo sintetico. Il risultato riguarda finestre con il solo flag dei pixel caldi, prive di saturazione e con nucleo intatto. La misura di riferimento è il centro della finestra pulita, non una posizione astrometrica assoluta. Resta da verificare il metodo sui pixel del 2026 prima di rivalutare il trasferimento. Replay identico e zero prove PixInsight. [Flag DQ UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps)
