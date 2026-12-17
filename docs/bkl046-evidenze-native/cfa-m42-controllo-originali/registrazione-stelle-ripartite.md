# M42 · Verifica della registrazione su regioni escluse dal fit

Il test usa 16 pose scientifiche CR2 con hash verificato, una come riferimento e 15 da confrontare. Le corrispondenze tra candidati puntiformi si ricavano dai due verdi Bayer aggregati. Una griglia di 4 × 6 celle assegna le celle pari al fit robusto e quelle dispari al controllo. Tutte le corrispondenze candidate delle celle di controllo entrano negli indicatori, anche quando il residuo è elevato.

Il controllo di identità riconosce 97 riscontri e lo spostamento inserito di −26, +14 pixel sensore viene recuperato da 96 riscontri. La somiglianza e il modello affine possono essere stimati in tutte le pose. Il modello affine porta 277 riscontri su 471 entro 2 pixel contro 220 su 471 della somiglianza. Anche con il modello affine il 90° percentile dei residui per posa resta tra 65 e 141 pixel. Il fit di sola traslazione soddisfa il minimo di inlier di addestramento in 3 pose su 15 e quelle tre lasciano 18 riscontri su 83 entro 2 pixel.

Le grandi code indicano che il metodo con queste corrispondenze non qualifica la registrazione. Il test non stabilisce se la causa sia una deformazione del campo, il riconoscimento errato delle sorgenti o il concorso di entrambe. Il prossimo confronto richiede riscontri indipendenti sull'identità delle stelle e un controllo della copertura delle corrispondenze, prima di riutilizzare queste pose per la fotometria o Drizzle.

I CR2, il dettaglio delle coordinate e i residui restano su H. Pubblicati sintesi e verificatore. Nessun avvio di PixInsight o chiusura scientifica deriva da questa verifica.

[Sintesi numerica](sintesi-stelle-ripartite.json) · [Verificatore](verifica-stelle-ripartite.py) · [Controllo precedente](registrazione-locale.md)