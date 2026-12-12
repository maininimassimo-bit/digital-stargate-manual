# BKL-046 · Osservazione dell'handle originale su DSG-Shared

Il collaudo ha avviato un processo testimone Python sulla VM con il modulo archiviato di custodia. Il testimone ha terminato normalmente dopo la lettura del proprio input. L'osservatore ha rilevato lo stesso PID e lo stesso FILETIME di creazione prima e dopo l'uscita, con codice zero sia sull'handle originale sia sul Popen. Il test non ha richiesto una nuova query per PID dopo l'associazione dell'handle.

Il controllo di produzione ha respinto entrambe le letture del testimone perché il profilo era Python. Il collaudo adatta il solo profilo di test alla versione del runtime nella VM e verifica che la configurazione PixInsight resti identica. Il coordinatore R4 e la chiusura grafica sono fuori dal perimetro di questo collaudo.

Il verificatore accetta la directory dei cinque moduli archiviati, il percorso dell'adattatore r4_drizzle.py e il percorso nuovo del rapporto. Legge soltanto fonti con le impronte fissate nel codice.
