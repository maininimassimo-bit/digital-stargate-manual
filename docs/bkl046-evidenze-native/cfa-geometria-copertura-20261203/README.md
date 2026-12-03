# BKL-046 · Controllo geometrico CFA Drizzle

La scena asimmetrica RGGB usa 16 esposizioni, uno spostamento distinto per fase e otto posizioni di misura. Le previsioni combinano le otto permutazioni e riflessioni degli assi FITS con i quattro versi possibili delle traslazioni sui due assi. Il minimo, sulle 496 coppie di ipotesi, del massimo scarto fra campioni è 0,328125. Il confronto nativo richiede residuo massimo entro 0,000001 per una sola ipotesi e peso positivo in tutti i campioni.

Un raster indipendente ha riletto i FITS e le matrici XDRZ dallo ZIP, riproiettato i pixel nella griglia e confermato tutti i 768 campioni previsti. Questo qualifica il riferimento geometrico offline. Resta da osservare quale ipotesi corrisponde agli esporti PixInsight e da verificare separatamente il comportamento delle maschere e la scala dei pesi.

Il generatore accetta una directory vuota e il generatore degli [ingressi CFA](../cfa-ingressi-copertura-20261203/). Il verificatore accetta runtime Astropy/NumPy, ZIP geometrico e un nuovo percorso di rapporto. Lo ZIP contiene percorsi XDRZ relativi e richiede staging prima dell'uso.
