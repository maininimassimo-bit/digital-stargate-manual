# BKL-046 · Scala dei flussi GO-9433 rispetto al recupero Deep47Tuc

I prefissi e gli header degli otto FITS GO-9433 coincidono con l'inventario. Il servizio pubblico STScI ACS Zeropoints Calculator ha restituito VEGAmag 26,422 e ABmag 26,508 per ACS/WFC F606W alle due date del 2003. Gli AB zero point ricavati indipendentemente da PHOTFLAM e PHOTPLAM negli header coincidono entro 0,003 magnitudini. L'integrale approssimato dei 90 profili sovracampionati va da 1,0098 a 1,0107.

Se si interpreta l'ampiezza positiva dei fit lunghi come flusso stellare, il controllo HSC ha magnitudine Vega equivalente mediana 23,29. Le quattro occorrenze irrisolte hanno mediana 25,50 e intervallo 24,75–27,08. Le ampiezze negative delle pose corte non vengono convertite in magnitudini. Il passaggio numerico resta condizionato al fit e non corregge o qualifica le sue incertezze dovute a sovrapposizione e rumore.

Nelle posizioni irrisolte, le precedenti iniezioni sul mosaico F606W in scala empirica non rientrano entro mezza magnitudine gia a ingressi di magnitudine 22 e oltre. I valori equivalenti dei fit irrisolti sono quindi piu deboli della regione di recupero osservata per quel metodo e quei pixel. Le due scale non costituiscono una calibrazione congiunta di apertura o una soglia di completezza. Il controllo HSC proviene da un'altra posizione e non trasferisce una misura di completezza ai quattro picchi.

Due repliche identiche. Nessuna prova PixInsight e nessuna chiusura scientifica.

[Calibrazione fotometrica ACS, STScI](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/zeropoints)
