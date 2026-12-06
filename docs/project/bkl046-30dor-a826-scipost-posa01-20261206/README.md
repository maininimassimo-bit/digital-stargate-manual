# BKL-046 · Prima posa A826 rigenerata e confrontata con il riferimento ESO

La ricetta `scipost` sulla posa `MUSE.2014-08-19T09:10:05.503` ha registrato l’uso di tutti e 24 gli IFU. La rilettura ha verificato l’intero TAR da 15.644.344.320 byte e le impronte dei cinque FITS, incluso `fov_clean.fits`. Le estensioni DATA e STAT del cubo hanno entrambe geometria 3.801 × 309 × 319 (spettro, y, x). Il TAR e i FITS sono conservati sullo storage di progetto. Il rapporto pubblicato contiene le impronte.

Il confronto con la posa storica ESO usa la griglia del cubo combinato e cinque canali OH con scarto spettrale nullo. Supporti storico e rigenerato coincidono nelle tre regioni. Le differenze riportate sono rigenerato meno storico, in unità di 10⁻²⁰ erg s⁻¹ cm⁻² Å⁻¹.

| Regione | Spaxel comuni | Differenza mediana di contrasto, canali adiacenti | Differenza mediana, secondo canale per lato |
| --- | ---: | ---: | ---: |
| Bersaglio | 14 su 25 | −0,397 | −0,885 |
| Corona 1,5–6″ | 376 | −0,120 | −0,342 |
| Corona 6–10″ | 1.668 | −0,226 | −0,459 |

Il rapporto conserva i valori DATA e STAT per canale. La propagazione delle varianze usa i termini diagonali del ricampionamento bilineare. Restano aperte la covarianza, le altre tre pose e la verifica sul cubo combinato. La prova A826 è un riferimento computazionale eseguito con EsoRex in ambiente Linux secondo la ricetta congelata e non costituisce una prova PixInsight.

Il lettore v2 consente il nome esatto `fov_clean.fits`, sottoponendolo allo stesso controllo del TAR, dell’impronta e del FITS. Il comparatore v2 riconosce le grafie equivalenti dei BUNIT con lo stesso fattore di scala e conserva le intestazioni originali nel rapporto della posa rigenerata. I collaudi respingono scale DATA o STAT errate, unità mancanti, ingressi difformi, archivio alterato e campionamento spettrale fuori tolleranza. Per ripetere i collaudi conservando i nomi originali dei file di produzione, copiare il lettore v2 come `rileggi-risultato-scipost.py` e il comparatore v2 come `confronta-posa01.py` nella rispettiva cartella di prova.

Le due esecuzioni del confronto hanno prodotto rapporti con lo stesso SHA-256: 44ca62cb786bb580c4f21ab7d4cd3d7b05cce98ef3c9a100ec9d8509e6ee1a39.
