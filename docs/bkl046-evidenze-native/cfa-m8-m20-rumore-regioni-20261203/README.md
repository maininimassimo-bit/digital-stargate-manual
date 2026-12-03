# BKL-046 · Rumore osservato per regioni del sensore CFA in M8–M20

Il programma controlla che la ricevuta osservativa e il replay archiviato coincidano byte per byte. Riproduce le dispersioni in apertura dalla matrice dei residui archiviati, con tolleranza 2 × 10⁻⁸ ADU per gli arrotondamenti. Usa gli stessi pesi compensati, i quattro tipi di parità e le due calibrazioni. Assegna tutte le finestre di una traccia alla stessa regione del sensore, separando x e y con le mediane delle 54 posizioni stellari.

L’interpolazione bilineare mantiene una dispersione inferiore a entrambi i depositi quando si omette a turno ciascuna regione. Analizzando ogni regione da sola, a 3 × 3 si trova un’eccezione G1 nella regione x e y superiori alle mediane, in entrambe le calibrazioni. Nelle 110 finestre di 14 tracce, la dispersione bilineare è circa lo 0,7% più alta del deposito da 1 pixel e il 20,3% più alta del deposito da 0,7 pixel. A 5 × 5 il bilineare mantiene una dispersione minore in tutte le combinazioni regionali.

La variabilità regionale riguarda lo stesso campo e le stesse pose divise in due gruppi. Le finestre possono condividere struttura residua e dati di ingresso. Le differenze di risoluzione dei metodi, la registrazione e il fondo restano nella misura. Il risultato non trasferisce il modello Square sintetico a Variable15 e non attesta un modello di rumore del sensore indipendente. [Controllo Square proiettivo](../cfa-fondo-square-proiettivo-20261203/README.md) · [Perimetro Variable15](../variable15-copertura-nativa-20261203/README.md)

Per riprodurre usare verifica.py con il percorso delle dipendenze Python, la cartella della misura CFA storica, il rapporto con le tracce stellari e un nuovo output. Nessuna prova nativa è stata avviata.
