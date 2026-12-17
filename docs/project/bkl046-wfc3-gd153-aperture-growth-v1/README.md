# BKL-046 · Contributo dell’anello 5–10 pixel su GD153 e GRW+70°5824

I due campioni usano il rivelatore WFC3/UVIS1, i tre filtri F438W, F606W e F814W e le aperture congelate di 5 e 10 pixel. Per GD153 uso 12 pose in quattro triplette, due per visita fisica. Calcolo il contributo dell’anello dalle somme archiviate e verifico la differenza dei colori ai due raggi con le somme corrette. La correzione d’apertura per ciascun colore è costante nelle quattro triplette e si annulla nei confronti. Uso pesi uguali per le due triplette di ogni visita e la covarianza già calcolata fra aperture annidate per propagare ERR e fondo.

Fra le due visite di GD153 gli effetti assoluti sono 0,43, 8,74 e 9,16 mmag rispettivamente per F438W−F606W, F438W−F814W e F606W−F814W. La coppia disponibile nel campione GRW+70°5824 sullo stesso chip dà rispettivamente 6,43, 9,54 e 3,11 mmag. Il colore con effetto maggiore differisce fra le due stelle.

Su GD153 due dei tre confronti fra visite superano tre volte l’incertezza formale con tutti i tre modelli di rumore. Entro le visite, i confronti fra i due dither raggiungono 4,04 mmag e nessuno supera tale soglia. I colori condividono filtri e pose. Ciascuna stella contribuisce una sola coppia di visite sul chip comune e le posizioni e le configurazioni osservative differiscono. L’esito documenta sensibilità al raggio nei due campioni. FILTER_COLOR/2 resta aperto.

Lo ZIP conserva tutti e tre i rapporti di ingresso e permette di ripetere offline l’analisi. Dopo l’estrazione passare la directory estratta come primo e secondo argomento di analizza.py e indicare un nuovo JSON come terzo argomento. [Protocollo](protocollo.json) · [Riscontro](riscontro.json)

