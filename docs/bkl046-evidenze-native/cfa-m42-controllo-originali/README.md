# M42 come terzo controllo CFA

Ispezione su 31 record CR2 originali dell'archivio M42 di Santiago Rodriguez, selezionati a intervalli regolari secondo l'ordine temporale interno di ogni gruppo. Per ogni membro sono stati verificati intervallo HTTP, ETag, prefisso già conservato, CRC32 ZIP, lunghezza ed EXIF. La rilettura ha ricalcolato SHA‑256 e decodificato il mosaico. [Dataset del produttore](https://amor.cms.hu-berlin.de/~rodrigus/datasets.html)

| Gruppo ZIP | Record | ISO | Esposizione |
| --- | ---: | ---: | ---: |
| lights | 16 | 1600 | 30 s |
| darks | 6 | 1600 | 30 s |
| flats | 5 | 100 | 2,5 s |
| biases | 4 | 1600 | 30 s |

LibRaw 0.21.4 ha letto una geometria visibile di 3908 × 2602 e una fase sensore RGGB per tutti i record. Il metadato di orientamento è 0 per i cinque flat e 5 per gli altri 26 record. I due membri IMG_7279.CR2 nelle cartelle darks e biases hanno SHA‑256 identico. Si osservano quindi 30 file distinti per contenuto. I componenti etichettati come bias hanno tempi incompatibili con l'impiego come bias. Per i flat manca un dark-flat con esposizione e ISO corrispondenti.

M42 è utilizzabile come campo di controllo per geometria e fase del mosaico. Il set a disposizione lascia aperta la verifica di calibrazione completa. Gli originali restano sull'archivio H. L'ispezione non ha richiesto PixInsight, ammissioni o modifiche al coordinatore.

[Rapporto completo](riscontro-raw.json) · [Verificatore](verifica.py)