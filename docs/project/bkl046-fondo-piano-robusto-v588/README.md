# BKL-046 · Stimatori del fondo piano e robusto v588

Il protocollo fissa prima della generazione otto regimi, un nuovo seme e gli stessi fotogrammi per i tre stimatori. I metodi sono media del cielo, piano ai minimi quadrati e piano robusto Huber. Il controllo usa 16.384 fotogrammi sintetici distinti. I criteri diagnostici richiedono bias assoluto entro otto elettroni e copertura empirica di almeno il 90% del flusso vero.

| Regime | Media del cielo | Piano ai minimi quadrati | Piano Huber |
| --- | ---: | ---: | ---: |
| Gradiente X, cielo asimmetrico | +47,49 e⁻ · 125/256 | +0,89 e⁻ · 249/256 | −0,32 e⁻ · 250/256 |
| Cielo contaminato | −54,64 e⁻ · 45/256 | −54,64 e⁻ · 45/256 | −53,53 e⁻ · 53/256 |
| Gradiente X e cielo contaminato | −53,46 e⁻ · 47/256 | −53,46 e⁻ · 47/256 | −52,28 e⁻ · 52/256 |

Entrambi i piani rimuovono quasi interamente il bias dovuto al gradiente X nella finestra asimmetrica. Nel caso contaminato, il segnale aggiunto è concentrato nei primi otto pixel di cielo in ordine di riga e il piano Huber lascia gran parte del bias. I due piani superano i criteri diagnostici in sei regimi su otto, la media in cinque. Sono conservati tutti gli esiti.

Due esecuzioni offline hanno restituito il rapporto identico. Il protocollo usa una sorgente sintetica di 16 pixel e trasforma la dispersione fra fotogrammi in un intervallo empirico. Restano aperti i test di recupero con PSF realistiche, contaminazione osservativa e percorso PixInsight nativo.
