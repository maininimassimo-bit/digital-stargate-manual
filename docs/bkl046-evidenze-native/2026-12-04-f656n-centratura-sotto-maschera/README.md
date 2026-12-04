# BKL-046 · F656N con centro stimato dai pixel disponibili

La prova usa le stesse quattro immagini UVIS2 e le 117 sorgenti del confronto a centro fisso. Per ogni ritaglio ricalcola ampiezza e centro su una griglia di 0,25 pixel intorno alla posizione Gaia. Il fit ignora i campioni rimossi. I confronti usano lo stesso stimatore sul ritaglio completo e sul ritaglio ridotto con centro fissato al risultato completo. Sono valutate 84.584 combinazioni di sorgente, posa, modello e maschera, comprese tutte le singole esclusioni e le coppie adiacenti orizzontali o verticali. Le due repliche producono lo stesso SHA-256.

Intervalli fra le otto combinazioni di posa e modello per il P90 dello scostamento moltiplicativo massimo per stella.

| Maschera | Informazione conservata | Centro fisso | Centro ricalcolato |
| --- | --- | ---: | ---: |
| 1 pixel | Almeno 95% | 1,67–2,64% | 2,34–3,76% |
| 2 pixel adiacenti | Almeno 95% | 1,84–2,87% | 2,97–4,70% |
| 2 pixel adiacenti | Meno dell'80% | 17,68–25,62% | 21,66–34,82% |

Nelle due fasce con almeno il 95% il P90 cresce in tutte le combinazioni di posa e modello. Lo spostamento massimo per stella ha P90 di 0,25 pixel in queste fasce, pari al passo della griglia. Il ritaglio e il fondo restano quelli del controllo completo. La misura isola la centratura dopo l'esclusione, mentre il trasferimento fuori campione richiede ancora un ritaglio costruito senza conoscere il centro integro, maschere reali del campo e una verifica del fondo e del flusso. Il rapporto conserva i conteggi delle soluzioni vicine al bordo di ricerca. NGC 6440 resta riservata e nessun criterio scientifico viene chiuso.
