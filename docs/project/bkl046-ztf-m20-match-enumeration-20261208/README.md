# BKL-046 · ZTF M20, sensibilità a tutti gli abbinamenti ammissibili

Il piano comprende 21 coppie lunari e sette controlli, con 56 visite distinte. La diagnostica precedente sceglieva, per ciascuna annata, l'abbinamento di copertura massima con distanza quadratica minima. Questo studio conserva le stesse sei variabili e tolleranze e visita tutte le assegnazioni di uguale copertura massima, senza riutilizzare una coppia. Intensità e rumore entrano solo nel calcolo dei risultati sugli abbinamenti enumerati. Il banco riproduce esattamente il numero di coppie e le quattro mediane della selezione precedente.

| Tolleranza | Coppie abbinate per assegnazione | Assegnazioni | Mediana d'intensità (DN) | Mediana del rumore robusto (DN²) | Mediana dei secondi momenti corretti (DN²) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stretta | 1 | 1 | +679,02 | +36,71 | +47,64 |
| Doppia | 5 | 14 | +406,69 a +679,02 | −6,13 a +43,55 | +11,96 a +32,00 |
| Solo stesso anno | 5 | 576 | +263,43 a +886,10 | −76,92 a +58,48 | −6,65 a +52,48 |

L'intensità resta positiva in tutte le assegnazioni. Con tolleranze doppie, la mediana del rumore robusto è positiva in 6 casi su 14, mentre la mediana dei secondi momenti corretti è positiva in tutti i 14. Con il solo vincolo dell'anno, sono positive rispettivamente in 264 e 424 casi su 576. Nel controllo stretto c'è un unico abbinamento. Il rapporto conserva esempi per ciascun estremo, i conteggi annuali e il risultato anche sui secondi momenti senza correzione.

Gli intervalli sono minimi e massimi osservati sulle assegnazioni ammissibili del piano finito. I conteggi sono descrittivi e condividono le stesse visite. Il confronto non assegna probabilità alle alternative, non misura un effetto causale lunare e non chiude i criteri BKL-046. PixInsight è rimasto chiuso.

Da copia estratta, con Python e un percorso d'uscita nuovo:

    python -I -S -B misura.py . replica.json

Gli ingressi fissati sono presenti nell'archivio. Il generatore confronta il rapporto precedente e verifica le quattro impronte delle fonti.
