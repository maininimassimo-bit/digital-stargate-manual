# BKL-051 F06 · Ripetizione dei flat M51 a 178 giorni

Il confronto rilegge 16 flat XISF di settembre in otto coppie disgiunte. Li confronta con le 20 coppie di marzo già misurate nelle serie con lo stesso filtro, senza riutilizzare i flat Hα, per i quali manca una serie omologa nel disegno. Sono state verificate le impronte del file e dell'header, le impostazioni dichiarate della camera e l'assenza di campioni ai due estremi UInt16. Il calcolo usa lo stesso frame intero e le nove regioni predefinite, senza esclusione di pixel.

| Filtro | Variazione della semivarianza temporale appaiata sul frame intero | Variazione della semivarianza per ADU di segnale dopo sottrazione illustrativa del bias di ottobre |
| --- | ---: | ---: |
| Blu | +0,08% | +0,27% |
| Green | +2,32% | −0,04% |
| L-Pro | −7,37% | +0,84% |
| Red | −16,23% | +1,69% |

Le durate di posa differiscono fra marzo e settembre per tutti e quattro i filtri. Il bias di ottobre dista 28 giorni dai flat di settembre e 206 da quelli di marzo. Dopo la traslazione illustrativa con lo stesso bias, il rapporto di semivarianza per ADU cambia meno del 2% sul frame intero per tutti i filtri. Il rapporto resta descrittivo e include le differenze di acquisizione. La misura del guadagno, del rumore in elettroni e dei controlli nulli richiede ancora livelli luminosi controllati e riferimenti al buio temporalmente abbinati. [EMVA 1288 Linear, metodo photon transfer](https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf)

Due esecuzioni hanno prodotto rapporti byte per byte identici. Le evidenze sono archiviate su K:. Zero prove native e zero chiusure scientifiche.
