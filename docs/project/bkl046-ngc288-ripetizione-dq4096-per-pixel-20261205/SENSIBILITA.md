# NGC 288 · Sensibilità della ricorrenza alla scala spaziale

Ho ripetuto il modello di sovrapposizione indipendente usando tasselli da 32, 64, 128 e 256 pixel. Ho verificato anche 16 traslazioni fra visite, con spostamenti di 1, 2, 4 e 8 pixel lungo ciascun asse in entrambi i versi. Il confronto esclude i bordi senza riavvolgere le coordinate.

| Categoria | Chip | Coincidenze esatte | Massimo dopo una traslazione | Intervallo osservato/atteso al variare dei tasselli |
| --- | ---: | ---: | ---: | ---: |
| Entrambe | 1 | 3974 | 2934 | 1,66–1,70 |
| Entrambe | 2 | 3856 | 2852 | 1,67–1,70 |
| Solo FLT | 1 | 450 | 97 | 42,53–43,74 |
| Solo FLT | 2 | 466 | 99 | 43,18–47,03 |
| Solo replay FLC | 1 | 799 | 40 | 26,63–27,87 |
| Solo replay FLC | 2 | 961 | 37 | 41,11–43,67 |

La ricorrenza dei disaccordi è concentrata alla stessa coordinata del rivelatore e persiste in tutte le scale del modello provate. Le traslazioni sono controlli deterministici di prossimità. La causa del segnale e l'applicabilità a PixInsight restano da verificare.
