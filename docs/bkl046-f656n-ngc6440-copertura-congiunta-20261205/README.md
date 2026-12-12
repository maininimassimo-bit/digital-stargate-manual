# BKL-046 · Copertura congiunta Gauss–Moffat su NGC 6440

Il controllo riproduce il risultato fotometrico congelato e confronta Gauss e Moffat sulle stesse 21 sorgenti riservate, nella stessa coppia di visite UVIS1.

| Intervallo | Coperto con entrambi i modelli | Coperto con uno solo | Scoperto con entrambi |
| --- | ---: | ---: | ---: |
| Nominale | 16 | 1 | 4 |
| Calibrato con fattore | 21 | 0 | 0 |
| Calibrato con termine in quadratura | 21 | 0 | 0 |

Il maggior numero di coperture si accompagna a un punteggio d'intervallo medio più alto, quindi peggiore secondo la metrica congelata. La differenza media con il nominale è +0,096 per il fattore e +0,062 per il termine in quadratura. L'ordine medio non cambia togliendo una sorgente di verifica alla volta. Il punteggio migliora per 5 e 4 sorgenti rispettivamente. Le coperture congiunte descrivono una sola coppia riservata e non stimano la copertura simultanea su nuovi campi o nuove visite.

Due esecuzioni hanno riprodotto il risultato. Il verificatore riceve le directory NumPy/Astropy e SciPy, e un percorso di output nuovo. Nessun avvio PixInsight o promozione di un modello.
