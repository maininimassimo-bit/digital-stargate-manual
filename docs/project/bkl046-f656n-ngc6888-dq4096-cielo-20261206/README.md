# BKL-046 · Riscontro celeste della regione DQ 4096 di NGC 6888

Il controllo proietta un campione regolare della posa `ifiv01leq` sulle altre quattro esposizioni F656N archiviate, tramite le WCS con distorsione dei singoli chip. Nelle immagini di riferimento richiede quattro pixel DQ zero per l’interpolazione bilineare. Se più chip della stessa posa forniscono un valore nello stesso punto, il campione di quella posa viene escluso. Per il confronto con supporto in entrambe le visite, il riferimento è la media delle due mediane per visita.

| Chip | Punti nella componente condivisa FLT/FLC, con riferimento in entrambe le visite | Correlazione di Spearman con il riferimento combinato | Correlazione fra le due visite di riferimento | Mediana candidata / riferimento, elettroni al secondo |
| --- | ---: | ---: | ---: | ---: |
| 1 | 7.761 | 0,761 | 0,081 | 0,0529 / 0,0278 |
| 2 | 5.002 | 0,618 | 0,065 | 0,0442 / 0,0232 |

Le due pose di riferimento IFIV02020 sono più concordi con la posa marcata, con correlazioni nelle singole comparazioni da 0,59 a 0,75. Per le due pose della stessa visita della candidata, IFIV01040, l’intervallo è 0,09–0,13. Il rapporto conserva separatamente la copertura, le statistiche per esposizione, i rifiuti dell’inversione WCS e il controllo sui pixel senza flag di entrambe le maschere.

Nella regione marcata le altre pose mostrano segnale sullo stesso cielo, e le due visite di riferimento discordano fra loro. PSF e fondo sono quelli originali di ciascuna posa. La validità dei singoli flag e la causa della grande componente condivisa rimangono indeterminate. Il replay AstroDrizzle e il controllo dell’allineamento e del fondo restano aperti.

Le due esecuzioni hanno prodotto lo stesso SHA-256, `1ad5f715e0d514d7f9096d5eca1d6e8d7d5c4e715e5c1a2ec6d13d4f52edfabf`.
