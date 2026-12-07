# Effetto dei pesi di rumore sulla geometria degli spostamenti subpixel

Le stesse quattro fasi e le stesse posizioni dei banchi WFC3/UVIS e ZTF Orion sono ricalcolate con righe pesate per l’inverso della deviazione standard. Per WFC3 si usano ERR, PHOTFLAM ed EXPTIME di ogni esposizione. Per ZTF si usa il rumore di fondo del quadrante convertito mediante il punto zero. Il rango numerico è valutato con il rapporto tra il minimo e il massimo valore singolare.

| Regione | Posizioni | Rapporto almeno 0,1 con pesi uniformi | Con pesi di rumore | Con pesi e 64 perturbazioni di ±0,05 px | Con pesi e 64 perturbazioni di ±0,10 px |
| --- | ---: | ---: | ---: | ---: | ---: |
| WFC3 UVIS1 | 78 | 40 | 37 | 12 | 4 |
| WFC3 UVIS2 | 86 | 47 | 44 | 13 | 2 |
| ZTF Orion CCD8 q1 | 83 | 35 | 21 | 0 | 0 |

Il totale sopra soglia passa da 122 a 102. Tutti i 20 attraversamenti sono verso il basso. Con fasi ideali e gli stessi pesi, tutte le 247 posizioni superano la soglia. Il JSON è stato riprodotto con una seconda esecuzione.

La soglia è diagnostica e le 64 combinazioni campionate misurano la sensibilità sul banco. Per ZTF si usa un rumore rappresentativo del fondo e per WFC3 l’incertezza del pixel osservato. Rimane da verificare la ricostruzione CFA con un confronto nativo a scala comune.
