# M20, verifica del ricentraggio sulle 53 aperture

Il braccio diretto è stato ricalcolato mantenendo le stesse 53 aperture, gli stessi insiemi di addestramento e verifica e la soglia S/N già applicata. Il centro locale di Hα determina lo spostamento comune delle tre righe, partendo dalle posizioni nominali in aria. Si integra con lo stesso algoritmo di prima e con semilarghezza 2,5 Å. I due bracci precedenti sono stati riprodotti. [Prova di partenza](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/ea0c8a2229466f9897ac31fa671ee912d7802b14)

Il ricentraggio cambia poco l'RMSE sui due quadranti valutabili. La riduzione rispetto al solo continuo r,i passa da 50,82% a 50,89% a nord-ovest e da 66,83% a 66,92% a nord-est. Il miglioramento resta positivo dopo ciascuna singola rimozione dall'addestramento o dalla verifica. L'entità resta sensibile al campione, soprattutto nel nord-ovest. Il solo predittore Hα ricentrato dà riduzioni del 47,76% e 65,23% sulla stessa coorte.

Il ricentraggio è una prova di sensibilità sulla stessa esposizione SDSS LVM 15922. I due quadranti con supporto insufficiente, la calibrazione assoluta, il trasferimento su esposizioni indipendenti e la prova nativa restano aperti.
