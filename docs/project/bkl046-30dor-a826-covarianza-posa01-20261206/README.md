# 30 Doradus · A826 · covarianza empirica della prima posa

Le due riduzioni della stessa esposizione MUSE `MUSE.2014-08-19T09:10:05.503` sono confrontate su cinque canali OH e sulla griglia celeste congelata. Il programma controlla il digest del cubo da 24 IFU e riproduce le numerosità e i contrasti mediani del riscontro appaiato. Entrano nella misura soltanto gli elementi validi in entrambi i cubi in tutti e cinque i canali.

I rapporti confrontano la varianza empirica del contrasto che include la covarianza tra canali con quella calcolata dalla sola diagonale. Le statistiche della tabella usano i residui dopo la rimozione di un piano lineare fisso su ciascun canale. La correlazione spaziale si riferisce al contrasto con i canali adiacenti.

| Regione | Elementi comuni | Rapporto con canali adiacenti | Rapporto con canali esterni | Correlazione X a un pixel | Correlazione Y a un pixel |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bersaglio 5 × 5 | 14 | 0,1239 | 0,6567 | 0,782 | supporto insufficiente |
| Anello 1,5–6 arcsec | 376 | 0,1831 | 0,3353 | 0,850 | 0,334 |
| Anello 6–10 arcsec | 1668 | 0,1531 | 0,3425 | 0,902 | 0,428 |

La mediana del contrasto con i canali adiacenti resta negativa quando si elimina un blocco spaziale alla volta, per larghezze di 4, 8 e 16 pixel e due origini della griglia. Gli intervalli osservati sono da −0,4217 a −0,3041 sul bersaglio, da −0,1576 a −0,0987 per l'anello interno e da −0,2345 a −0,2110 per l'anello esterno.

Le matrici descrivono il campo delle differenze fra queste due riduzioni. La relazione con la covarianza strumentale richiede misure indipendenti. La cancellazione a blocchi misura la sensibilità del confronto. Il bersaglio ha soltanto 14 elementi comuni e l'equivalenza scientifica resta aperta.
