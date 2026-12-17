# WFC3 LMC · Sensibilità ai residui empirici tra chip

Si riproducono il riscontro astrometrico e la geometria pesata della visita GO-17905. La propagazione usa 129 occorrenze holdout delle quattro coppie ammesse dal controllo sulle ancore. Tre coppie attraversano i chip. Ogni residuo è applicato da solo sul supporto comune alle cinque pose e solo quando coincidono i chip della coppia osservata. Ogni coppia ha supporto su entrambi i piani della prima posa, 72 e 73 nodi.

In ognuno degli otto confronti coppia/piano, il P10 del conteggio sopra soglia con cinque pose supera il maggiore P90 dei quartetti che contengono la coppia. Sul piano UVIS1, i P10 delle cinque pose vanno da 56 a 59 e i massimi P90 dei quartetti da 41 a 43,1. Sul piano UVIS2, gli intervalli sono 51–53,4 e 37–40. I quantili descrivono gli scenari misurati. Le occorrenze possono condividere stelle e pose.

Rettifica del confronto nominale aggregato. I totali dei cinque quartetti unici sono 64, 69, 68, 67 e 70 sui 145 nodi comuni. Il valore 73 risulta scegliendo il miglior quartetto separatamente su ciascun piano. Il totale comune delle cinque pose è 112.

La prova lascia aperti lo spostamento simultaneo delle pose e il confronto CFA nativo a scala comune. Le due esecuzioni hanno prodotto lo stesso JSON. Per riprodurre, passare a propaga.py le directory del confronto astrometrico LMC, delle acquisizioni LMC e della geometria cross-chip, il file pesi.py, le dipendenze Astropy e la directory di lavoro, in quest'ordine.
