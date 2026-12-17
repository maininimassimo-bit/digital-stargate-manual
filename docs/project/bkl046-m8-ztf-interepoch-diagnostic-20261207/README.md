# Diagnostica del segnale diffuso M8 tra il 2018 e il 2019

Il confronto trasferisce il metodo a quadranti già applicato a M20. Su M8 lo si usa a fini diagnostici, con tre visite ZTF per anno e un massimo di 131 pixel SHASSA, sotto il minimo di 250 del protocollo M20. I campioni ZTF sono convoluti a 4″ nominali. VPHAS+ è campionato sulle immagini native e SHASSA ha una risoluzione più grossolana. Gli offset additivi delle visite sono stimati separatamente per anno usando le sovrapposizioni negli altri tre quadranti. Lo stesso vincolo vale per i modelli del continuo.

| Campo SHASSA | Notti valide per anno | Pixel | ZTF 2018/2019, MAGZP | ZTF 2018/2019, con offset | NB659/ZTF 2018 | NB659/ZTF 2019 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 119 | almeno 1 | 128 | 0,6653 | 0,9971 | 0,1892 | 0,2017 |
| 119 | almeno 2 | 105 | 0,6627 | 0,9952 | 0,2558 | 0,2620 |
| 153 | almeno 1 | 131 | 0,6173 | 0,9981 | 0,0136 | 0,0099 |
| 153 | almeno 2 | 103 | 0,5533 | 0,9947 | 0,2708 | 0,2553 |

Le colonne mostrano correlazioni di rango sui residui dopo piano+r+i. Le due colonne NB659 adottano MAGZP e offset intrannuali. Le griglie SHASSA 119 e 153 proiettano lo stesso cielo e i rispettivi risultati non costituiscono campioni indipendenti.

Con 1 024 ricampionamenti appaiati per origine e almeno sei blocchi per griglia, il limite inferiore al 2,5° percentile della correlazione fra epoche ZTF supera 0,978 in tutte le 34 griglie ammesse nei quattro pannelli. In ciascun pannello almeno un intervallo percentile include zero per NB659/ZTF 2018 e almeno uno per NB659/ZTF 2019. I ricampionamenti sono condizionati ai residui raccolti nei quadranti esclusi, senza rifare le stime. La concordanza interna ZTF si ripete in M8. Il segno negativo di NB659/ZTF osservato in M20 non è riprodotto in modo robusto su questo campione M8. Restano aperti il confronto esterno con copertura sufficiente, l'omogeneizzazione PSF nelle bande VPHAS+ e la calibrazione assoluta del diffuso.

Le due esecuzioni producono lo stesso rapporto SHA-256 b6cd8072da0b159632adf839e0def88c1f6efd8a9468b166546b8cf472ad9482. L'aggiunta del ricampionamento lascia identiche le stime puntuali. Non sono state eseguite prove PixInsight.
