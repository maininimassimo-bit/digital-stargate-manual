# BKL-046 — Controlli NGC 2808 per il criterio della posa gemella

Le due pose lunghe UVIS F814W del programma GO-11665 forniscono 1.024 candidati di eventi transitori, selezionati in precedenza senza consultare le maschere. Entrambe le maschere ricalcolate di riferimento li escludono tutti. Il replay ha riprodotto, per ciascun candidato, la stessa posizione intera del campione più vicino e lo stesso quadrato di quattro campioni nella gemella. Lo scarto numerico tra le due proiezioni WCS deve restare sotto 0,001 pixel su ciascun asse.

L'esito primario ha denominatore eleggibile zero. Tutti i 1.024 pixel centrali portano già il bit 4096 nell'archivio. Il criterio sperimentato su Omega Centauri, circoscritto ai pixel esclusi soltanto dalla nuova maschera, li lascia quindi tutti esclusi fin dall'inizio. Il campione non permette di stimare la frequenza di riammissione nel dominio eleggibile.

L'analisi esplorativa dei campioni nella gemella mostra perché il vincolo sulla maschera d'archivio è sostanziale. Valutando la sola pulizia dei campioni nella gemella, 1.023 candidati su 1.024 passerebbero con il campione più vicino e 988 con tutti e quattro. La classificazione degli eventi resta indiziaria. Questi conteggi precedono le verifiche di apertura fotometrica e non sono tassi di falsi recuperi. Il replay non produce chiusure scientifiche.
