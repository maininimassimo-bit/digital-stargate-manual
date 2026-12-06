# BKL-046 — iniezioni WFI al bersaglio e taglio dei pixel

Il controllo usa le quattro pose originali, verificando gli hash dei FITS, e ricalcola tutte le 18 ampiezze senza iniezione. In ciascuna posa tutti i 1.519 pixel della finestra del bersaglio rispettano il taglio operativo di 65.000 ADU. Il modello normalizza la traccia sulla finestra ammessa. Il rumore iniettato per pixel è poissoniano e indipendente, con i tre scenari di guadagno della replica dei flat.

Per il mancato superamento della soglia si valuta la funzione generatrice della somma centrata dei contributi poissoniani con coefficienti anche negativi. Per il superamento del taglio in almeno un pixel si sommano limiti superiori di Chernoff per pixel. La somma dei due limiti è calcolata in scala logaritmica, così la probabilità complementare rimane distinguibile anche quando la probabilità di recupero arrotonda a 1. Le soglie dei controlli, i pesi, le basi di fondo e le geometrie sono fissati.

Superano il requisito condizionale del 95% 0, 3, 24, 54 e 54 scenari su 54 a 2.048, 4.096, 8.192, 16.384 e 32.768 ADU rispettivamente. A 16.384 ADU il peggior limite superiore sul logaritmo naturale della probabilità congiunta di fallimento è −290,005. Il margine minimo tra valore medio iniettato e taglio operativo resta superiore a 62.986 ADU in tutti gli scenari. Il risultato riguarda il taglio software del modello. La curva di non linearità del rivelatore, l'incertezza del fondo, la calibrazione del flusso assoluto e il recupero su dati indipendenti restano da qualificare.

Il rapporto e la replica, archiviati su H: insieme al codice, coincidono byte per byte con SHA-256 366e6394d7221cbd87f6103c5f3757c6c98371c112f16161e2d2cfbae0871949.
