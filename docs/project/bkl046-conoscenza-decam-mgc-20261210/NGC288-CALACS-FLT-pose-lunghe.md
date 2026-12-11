# BKL‑046 · Rilettura del replay CALACS sulle pose lunghe NGC 288

Il controllo confronta i FLT MAST e i FLT del replay CALACS 10.4.1 già conservato per le stesse otto pose ACS/WFC F606W da 130 s. Prima del confronto verifica le impronte dei 16 FITS, la corrispondenza delle esposizioni e la geometria dei 16 chip. Il replay era stato eseguito con `PCTECORR=OMIT`. La rilettura usa le coordinate del rivelatore e conserva le maschere DQ di entrambi i prodotti.

- Su 134.217.728 pixel per piano, tutti i valori SCI ed ERR coincidono. Le posizioni con valori non finiti coincidono secondo il confronto numerico eseguito.
- Cambiano 624.963 valori DQ. In ogni caso il bit 4096 è presente nel FLT MAST e assente nel replay. Gli altri bit coincidono.
- Con raggio 12 px e i due anelli di fondo congelati, 291 valutazioni sono misurabili sul supporto comune e lo scarto fotometrico massimo osservato è zero. Dieci valutazioni risultano misurabili soltanto con la maschera del replay. Il calcolo conserva 888 esiti del campione precedente, di cui 133 privi di un chip comune utile.

Il confronto estende il precedente riscontro su 64 posizioni puntuali all’intero rivelatore e quantifica quanto la maschera incida sulla disponibilità delle misure. L’assenza del bit nel replay richiede ancora evidenza indipendente prima di accettare scientificamente i pixel coinvolti. Restano aperti il recupero dei nuclei saturi, la nuova ricalibrazione CTE delle pose lunghe e la calibrazione del flusso assoluto.

[Riscontro e impronte degli ingressi](NGC288-CALACS-FLT-pose-lunghe-riscontro.json)

## Misure ottenute soltanto con la maschera del replay

A 12 px, le dieci misure disponibili soltanto nel replay riguardano nove sorgenti. Nel confronto MAST FLT/FLC, tutte e dieci riportano supporto insufficiente per entrambi gli anelli di fondo. Quattro delle nove sorgenti hanno almeno due misure MAST valide per visita su altre esposizioni. Il risultato distingue l'aumento della disponibilità dalla verifica del flusso. Il replay era stato eseguito con `PCTECORR=OMIT`.

[Riscontro per le misure disponibili soltanto nel replay](NGC288-CALACS-FLT-misure-solo-replay-riscontro.json)
