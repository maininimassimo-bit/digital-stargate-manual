# Propagazione dei residui WFC3 misurati sulla geometria subpixel

Il rapporto astrometrico precedente si riproduce byte per byte. Per ciascun residuo differenziale delle stelle holdout si applica al banco pesato lo spostamento coerente di una sola posa, iabj01yvq. Si mantengono le stesse posizioni e gli stessi pesi. Il controllo a vettore nullo recupera tutti i rapporti singolari nominali entro 1e-14.

| Chip | Stelle holdout | Punti nominali sopra soglia | P10, mediana, P90 con fixed7 e correzione di traslazione | Scenari con almeno un punto perso |
| --- | ---: | ---: | --- | ---: |
| UVIS1 | 174 | 37 su 78 | 33, 35, 37 | 161 su 174 |
| UVIS2 | 148 | 44 su 86 | 39, 44, 48 | 97 su 148 |

Per fixed7 con traslazione stimata sul campione di addestramento, il P90 della norma misurata è 0,096 px su UVIS1 e 0,070 px su UVIS2. Anche quando il totale sopra soglia resta simile, cambiano i punti che superano il criterio. Il JSON conserva anche le altre due misure dei centri e gli scenari senza correzione di traslazione.

Restano quattro coppie posa/chip con supporto insufficiente. I quantili descrivono gli scenari osservati, tutti relativi alla medesima visita. La misura combina incertezza della registrazione e dei centri stellari. Il risultato lascia da qualificare la perturbazione congiunta delle quattro pose e la ricostruzione CFA nativa a scala comune.

Per riprodurre, passare a propaga.py i percorsi del banco WFC3, del banco delle fasi, del banco dei pesi, delle dipendenze Astropy 7.2.0 e della directory di lavoro, in quest'ordine. Per il replay si usano le copie locali sigillate dei FITS e del catalogo. Due esecuzioni hanno prodotto lo stesso JSON.
