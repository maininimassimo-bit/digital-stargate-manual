# MUSE A826, confezionamento di una finestra della singola posa

Il preparatore richiede una ricevuta di archivio per una delle quattro pose A826, con tutte le 24 IFU verificate e senza OOM nel guest, e il rapporto che lega quella ricevuta al cubo integrale. Verifica le impronte del cubo e della tabella ridotta. Ritaglia 11 piani di coordinate direttamente dalla WCS del cubo integrale della posa, mantiene la griglia celeste e ricontrolla 99 trasformazioni dopo la scrittura. Usa la stessa tabella ridotta in coordinate native e ritaglia le righe aggiungendo 3,125 Å oltre i due estremi della griglia. La consegna registra le impronte di ciascun artefatto e prepara il SOF per muse_scipost_make_cube. Nessuna ricetta viene lanciata.

Nel collaudo sintetico la tabella conserva 19 righe nella finestra. Due invocazioni producono gli stessi pixel, gruppi di righe, metadati scientifici e trasformazioni WCS. Le checksum FITS restano valide e le impronte dei singoli file possono variare per i commenti di timestamp. Il rapporto sintetico ripetuto ha impronta identica. Sono stati respinti una posa scambiata, le impronte errate delle due ricevute, un collegamento a cubo diverso e la modifica della tabella ridotta a dimensione invariata. Nessun pacchetto viene pubblicato in questi casi.

Il pacchetto reale richiede la ricevuta e il cubo della prima posa, ancora in elaborazione. Prima di attribuire equivalenza occorrono l'esecuzione separata con il modulo verificato e il confronto sui cinque canali interni.

Il formato del comando separato è Cube. La ricetta integrale usa sdpCube, valore assente dal modulo make_cube. Il confronto scientifico richiede DATA e STAT e verifica la griglia, indipendentemente dal diverso involucro FITS.
