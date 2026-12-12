# BKL-046 — Coppie ristrette osservate in entrambe le esposizioni corte GO-9433

Fra 1.682 sorgenti abbinate e prive di flag nel nucleo, il programma cerca coppie di vicini reciproci in entrambe le esposizioni. Richiede separazioni fra 2,5 e 6 pixel e differenza assoluta fra le visite entro 0,5 pixel. Sui FITS verifica due massimi locali distinti, con vicinato 3 × 3 privo di flag, in entrambe le esposizioni.

Il controllo ha trovato 11 coppie non sovrapposte, tre sotto 4 pixel in entrambe le visite. La minima separazione osservata è 2,55 pixel e la differenza mediana fra le separazioni è 0,19 pixel. L’ordine delle altezze di picco al netto del fondo è concorde in 10 coppie su 11.

Queste sono coppie osservate di massimi ripetuti. Il rapporto delle altezze di picco non misura il rapporto fotometrico integrato e il catalogo non stabilisce la completezza per coppie irrisolte. I casi forniscono controlli positivi nativi da conservare per SATURATION_BLEND/2. Nessun avvio PixInsight.

Riproduzione. Eseguire observed-pairs.py passando la directory FITS v756, short-matches.json v757 e flux-ledger.json v761. I FITS e i JSON sono verificati per SHA-256.
