# BKL-046 · Inviluppo A826 con supporto distinto per canale

Il confronto rilegge i quattro ritagli ESO delle pose e la finestra del cubo combinato, con impronte fissate. I cinque canali sono confrontati sulla stessa griglia celeste con campionamento per vicinanza e bilineare. Per ogni contrasto si usa il canale centrale e la coppia laterale indicata. Un voxel è utilizzabile se DATA è finito e STAT è finito e positivo.

Il primo inviluppo richiede che ogni posa contribuisca con tutti e cinque i canali. Il secondo permette che ciascuno dei tre canali del contrasto attinga a un insieme diverso di pose, con pesi non negativi e somma uno. Per lo stesso insieme di spaxel, il secondo intervallo contiene sempre il primo. Un caso sintetico con canali supportati da pose diverse ha verificato il calcolo degli estremi.

| Campionamento | Distanza laterale | Spaxel coperti con supporto per canale | Sotto / sopra l'inviluppo | Sotto / sopra sugli stessi spaxel con almeno una posa completa |
| --- | ---: | ---: | ---: | ---: |
| Bilineare | ±1,25 Å | 24 | 7 / 8 | 7 / 5 |
| Bilineare | ±2,50 Å | 25 | 0 / 4 | 0 / 4 |
| Più vicino | ±1,25 Å | 25 | 6 / 2 | 6 / 2 |
| Più vicino | ±2,50 Å | 25 | 0 / 2 | 0 / 2 |

Il supporto più ampio riduce le incompatibilità in vari casi. Una parte del contrasto del cubo combinato resta fuori dall'intervallo anche quando ogni canale può usare un insieme di pose diverso. I conteggi usano una tolleranza numerica di 0,05 nelle unità del cubo. Restano da verificare i pesi e la reiezione cosmica sulle tabelle di pixel prima del ricampionamento, e l'attribuzione alle singole pose. Il rapporto comprende anche le due corone di controllo e la distanza mediana degli spaxel che cadono fuori intervallo.

- [Inviluppo precedente su pose con tutti e cinque i canali](../bkl046-30dor-a826-miscela-pose-20261204/README.md)
- [Griglia comune per i cinque canali OH](../bkl046-30dor-a826-finestra-combinazione-20261205/README.md)

Le due esecuzioni hanno prodotto lo stesso SHA-256 **c6b700ec69889d584ebdd1867013614fcecbcaefc3fb3b91b6ad1fbfde53eeb1**.
