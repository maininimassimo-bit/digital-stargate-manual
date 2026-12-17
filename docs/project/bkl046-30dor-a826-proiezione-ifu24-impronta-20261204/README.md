# 30 Dor A826 — allineamento diagnostico dalle impronte dei cubi singoli

I quattro cubi ESO coprono l’intero campo e forniscono, per ciascuna posa, tre piani spettrali consecutivi attorno a 6568,74 Å. L’impronta osservata comprende i centri con DATA finito e STAT finito e positivo. Il modello usa i due estremi geometrici di ciascuno dei 1152 slice, allargati transversalmente di mezzo spaxel per lato, con la trasformazione e la rifrazione già verificate nel replay nominale. Entrambe le impronte sono espresse nella griglia A826.

Per ciascuna direzione si misurano i due estremi dell’impronta. Una traslazione è stimata dai punti medi degli estremi in otto direzioni e verificata nelle otto direzioni intercalate. Un controllo per ogni posa e piano recupera la traslazione aggiunta di (+2,57, −1,31) spaxel senza alterare i residui. La stima utilizza l’impronta dell’intero campo e nessuna coordinata dei pixel segnalati né misura del residuo H‑alfa.

| Posa UTC | Traslazione x, y (spaxel) | Errore massimo agli estremi riservati (spaxel) | Distanza minima riproiettata (±6 Å) | Minimo con ulteriore ±2 spaxel per asse |
|---|---:|---:|---:|---:|
| 09:10:05.503 | +0,383, −0,495 | 2,361 | 0,734″ | 0,328″ |
| 09:21:26.136 | +0,359, −0,337 | 0,992 | 1,555″ | 1,150″ |
| 09:32:45.366 | +0,041, −0,146 | 0,445 | 2,382″ | 1,978″ |
| 09:44:05.439 | +0,056, +0,044 | 0,577 | 3,209″ | 2,806″ |

La prima posa resta il caso più sensibile. Forzando uno spostamento aggiuntivo fino a 4 spaxel per asse, il modello ammette una sovrapposizione nella prima posa. Anche l’allineamento stimato della seconda posa varia tra i piani e la traslazione della quarta peggiora leggermente i punti medi nelle direzioni riservate. Questi controlli riguardano il perimetro del campo e la sensibilità geometrica. Il residuo sul perimetro non fissa un intervallo di confidenza per la registrazione locale. Le tabelle di pixel effettive e i pesi di ricampionamento restano necessari per stabilire il contributo diretto o indiretto dell’IFU 24.

Il rapporto JSON include le tre stime per posa, i residui dopo traslazione e dopo traslazione di segno opposto e le prove a ±1, ±2 e ±4 spaxel. Due esecuzioni hanno prodotto lo stesso JSON. Nessuna prova nativa PixInsight è stata eseguita.

[Proiezione nominale e provenienza degli ingressi](../bkl046-30dor-a826-proiezione-ifu24-20261204/README.md)
