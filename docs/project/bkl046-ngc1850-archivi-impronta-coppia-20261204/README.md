# BKL-046 · NGC 1850, impronte spettrali nei cataloghi ESO e MAST

La ricerca ESO usa le posizioni Gaia DR3 delle stelle 61 e 617 dentro le impronte dichiarate e richiede copertura da 655 a 675 nm. Le due interrogazioni restituiscono gli stessi 20 prodotti MUSE. [Accesso programmatico ESO](https://www.eso.org/cms/eso-data/programmatic-access.html)

Per MAST è stata completata una ricerca per centri nel rettangolo più ampio 76,46°–77,88° in ascensione retta e −69,02°–−68,51° in declinazione, con lo stesso vincolo in lunghezza d'onda. Lo stato TAP è OK e il limite delle righe è 2000. Nessuna delle 127 impronte restituite, fra cerchi e poligoni, include una delle due posizioni. Il controllo positivo recupera il centro della fenditura STIS obb642tmq. La fenditura più vicina è questa stessa osservazione, a 20,78″ dalla 61 e 20,24″ dalla 617. [Servizio MAST ObsCore](https://mast.stsci.edu/vo-tap/)

L'interrogazione diretta delle impronte MAST senza limite sui centri non è arrivata a un esito utilizzabile per errore HTTP 400 e timeout. Il risultato MAST si applica al rettangolo indicato e alle righe che dichiarano copertura spettrale. Resta aperto il reperimento di spettri indipendenti. [Copertura WiFeS delle due sorgenti](../bkl046-ngc1850-wifes-copertura-coppia-20261204/README.md)

I CSV ESO e il VOTable MAST sono conservati su H. Due esecuzioni del verificatore hanno prodotto lo stesso JSON. Il verificatore accetta la radice dell'archivio coordinatore e la directory con i metadati preservati. La verifica è offline e lascia aperta la validazione scientifica.
