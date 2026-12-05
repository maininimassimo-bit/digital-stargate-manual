# BKL-046 · Copertura M51 con il limite RAW per canale

I tre CR2 vengono riletti e verificati per SHA-256. La geometria riproduce i conteggi congelati sull'intera griglia. Per ogni posa e canale si esclude un contributo se almeno un campione a peso bilineare positivo raggiunge il limite dichiarato da LibRaw. Per rosso e blu il limite riportato è 12.507 DN in tutte le pose. Il controllo sintetico verifica che un campione al limite contribuisca all'esclusione soltanto quando il peso è positivo.

| Trasformazione | Pixel a cui cambia il numero di pose con entrambi i canali | Pixel che perdono tutte le pose con entrambi i canali | Pixel che conservano tre pose valide in entrambi i canali |
| --- | ---: | ---: | ---: |
| Similarità | 1.150 | 429 | 16.571.817 |
| Affine | 1.142 | 427 | 16.571.130 |

Il limite è un criterio del decoder. Il risultato quantifica la perdita di supporto indotta da quel criterio e conserva la matrice delle transizioni, da zero a tre pose, per ciascun canale. Restano aperti la soglia fisica di linearità, i pixel difettosi, il recupero del flusso nelle aree escluse e il confronto con PixInsight. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages`, `--vc` e un nuovo `--output`. Verifica geometria, acquisizione, fotogrammi e wheel del decoder prima della scansione.
