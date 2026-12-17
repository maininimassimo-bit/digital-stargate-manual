# BKL-046 · Maschere di controllo CFA Drizzle

Lo ZIP contiene otto sidecar che sostituiscono soltanto il primo XDRZ della serie con pesi variabili nel [pacchetto congelato](../cfa-ingressi-copertura-20261203/). Per ciascuno dei quattro schemi Bayer, un controllo marca il pixel (3,3) nel colore del rivelatore e il secondo lo marca in un altro canale. I restanti quindici sidecar e tutte le immagini restano gli originali.

Il generatore verifica in rilettura che ogni mappa contenga un solo flag e che ogni altro campo XDRZ coincida con l'originale. Il riferimento analitico prevede una riduzione di una sola unità di peso nella cella (7,7) e nel canale corrispondente. Nel controllo con canale diverso prevede peso invariato. Dove il pixel era l'unico contributo al canale, il supporto si azzera. Per il verde resta l'altro contributo.

Queste sono previsioni per la convenzione di coordinate nel rivelatore. La prova in PixInsight deve verificare tale convenzione, le matrici e la scala dei pesi prima di confrontare le mappe. Il generatore richiede una directory di uscita esistente, lo ZIP degli ingressi e il sidecar storico integer-b-mask-green.xdrz con l'impronta fissata nel codice. Nessuna richiesta di ammissione e nessuna esecuzione nativa.
