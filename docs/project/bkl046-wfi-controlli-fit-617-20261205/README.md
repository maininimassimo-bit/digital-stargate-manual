# NGC 1850, controllo spaziale del fit WFI di 617

Quarantotto posizioni di controllo su una griglia di 16 secondi d'arco, centrata su 617 e proiettata con la trasformazione della singola posa. Le finestre sono disgiunte all'interno di ciascuna posa. La selezione geometrica comprende tutte le posizioni stabilite. Eventuali sorgenti e strutture diffuse nelle finestre fanno parte del confronto.

Sono replicate esattamente le 18 misure del fit congiunto su 617. Alle posizioni di controllo sono traslati anche i tre template dei vicini, per mantenere lo stesso modello statistico locale. Con 48 controlli, il rango inferiore di 617 va da 1/49 a 7/49 e quello superiore da 43/49 a 49/49. Per il template nominale il rango inferiore e 3/49 per entrambi i fondi. Da 11 a 21 controlli hanno ampiezza positiva a seconda del modello.

Per ogni controllo si calcola anche lo spostamento lineare esatto prodotto da un template coincidente, con maschere e pesi fissi. La soglia empirica e il maggiore fra zero e il massimo degli altri 47 controlli. A 8192 ADU la superano da 44 a 48 posizioni su 48 e a 16384 tutte. Per 617, usando tutti i controlli, 8192 ADU superano la soglia per 8 modelli su 18 e 16384 per 18 su 18. Il calcolo non aggiunge il rumore del segnale iniettato e non esprime un limite fisico, una probabilita di rilevamento o una calibrazione spettroscopica. I ranghi descrivono questo campo e questo campione di controlli.

Le repliche hanno SHA-256 BD90335345DAFF74B6320BC444E017229407F9F30A511124F6A9ECD3F54E3844. Il piano fissa codice, piano e risultato del fit di partenza. Le immagini ESO e le quattro trasformazioni di lastra sono rilette dai rispettivi pin.

    python -B controlli.py DIRECTORY_WFI RAPPORTO_AFFOLLAMENTO DIRECTORY_FIT piano-controlli.json nuovo-riscontro.json
