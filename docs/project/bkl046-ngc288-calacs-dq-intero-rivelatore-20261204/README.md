# BKL-046 · NGC 288, confronto integrale delle maschere DQ dopo CALACS

Il confronto estende le 64 finestre fotometriche del lotto CALACS alle matrici complete dei due chip. Abbina le otto pose F606W da 130 s usando la stessa posa, lo stesso chip e la stessa coordinata del rivelatore. I prodotti FLT originali sono vincolati alle impronte del manifesto storico. I prodotti FLT ricalibrati con PCTECORR impostato su OMIT sono vincolati alle impronte del rapporto CALACS. Le matrici SCI ed ERR sono confrontate bit per bit.

| Misura | Pixel |
| --- | ---: |
| Confrontati su 16 coppie di matrici | 134.217.728 |
| Con bit DQ 4096 nell’originale e senza quel bit dopo CALACS | 624.963 |
| Dei quali con il solo bit 4096 nell’originale | 573.147 |
| Dei quali con altri bit DQ contemporaneamente impostati | 51.816 |
| Con bit 4096 aggiunto | 0 |
| Con variazioni di altri bit DQ | 0 |
| Con variazioni di codifica SCI o ERR | 0 |

Il bit 4096 era presente nello 0,466% dei pixel originali. Nel lotto esaminato la ricalibrazione ha cambiato l’informazione DQ, mentre i valori scientifici e di errore conservano la stessa codifica su tutto il rivelatore. Il confronto isola così la differenza di maschera per interpretare il recupero fotometrico già misurato sulle aperture selezionate. La validità fisica dei singoli flag e l’effetto sulle routine native PixInsight rimangono criteri aperti.

Il verificatore riceve, nell’ordine, la cartella con gli FLT originali e il relativo manifest.json, la cartella del lotto CALACS con riscontro.json ed export/result, la directory delle dipendenze Python NumPy e Astropy e un nuovo percorso JSON di uscita. Le due letture dei prodotti ricalibrati, dall’archivio H e dalla sorgente O, producono lo stesso rapporto. Le immagini FITS sono custodite su H. Questo incremento pubblica il confronto, le impronte dei rapporti sorgente e il verificatore.
