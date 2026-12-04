# BKL-046 MARS · Verifica della politica DQ nei prodotti XISF

Il lettore candidato verifica quattro parole chiave FITS sui prodotti XISF. Controlla la maschera dei bit ammessi, l'impronta del protocollo, l'impronta DQ e l'impronta dell'immagine originale. Tutti e quattro i record devono comparire una volta e nello stesso elemento immagine. Le impronte attese provengono dal fascicolo candidato dei due FITS.

Il banco legge le nuove copie FITS e costruisce prodotti XISF di prova. Per Orion il controllo esistente ha ricostruito la correzione su 9.461.760 pixel e ha verificato 1.089 posizioni WCS. Per M20 sono state confrontate due istantanee di prova identiche. Il nuovo lettore ha respinto nove mutazioni per Orion e otto per M20, tra cui parola chiave mancante, duplicata, fuori dall'immagine o con un'impronta alterata. Il lettore precedente accettava il prodotto Orion senza l'impronta della politica DQ quando i pixel erano invariati. Il banco ha riprodotto questo caso e verificato il rifiuto con il controllo aggiuntivo.

La seconda esecuzione ha prodotto gli stessi byte. Il modello Orion e la serializzazione XISF sono fixture. Il salvataggio dei metadati da PixInsight 1719 e il collegamento al launcher operativo restano da qualificare. Nessuna prova nativa, richiesta R4 o chiusura scientifica.
