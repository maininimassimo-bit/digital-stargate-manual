# BKL-046 · Corrispondenze Gaia nelle pose brevi e controllo sulla posa lunga NGC288

La prova rileva i massimi sulle immagini prima di associarli al catalogo. Esclude le otto sorgenti scientifiche e usa i tasselli riservati alla stima per il voto di traslazione. Mantiene la fascia di magnitudine, la soglia SNR, i minimi di 24/16 ancore e il P90 massimo di 0,75 px. Registra le mancate associazioni oltre ai residui.

Nei quattro chip delle due pose brevi la WCS iniziale produce da due a sei corrispondenze univoche di stima. Il voto entro 32 pixel ha al massimo quattro sorgenti per traslazione e nessun massimo dominante. Non si procede quindi al fit dei chip brevi. Nella posa lunga di controllo, j9l9abyqq, il voto trova lo spostamento nullo con 274 e 329 ancore e il P90 sui tasselli riservati e 0,36 e 0,42 px. Sono state associate 300/339 e 324/351 sorgenti candidate di verifica, rispettivamente.

Il controllo lungo verifica che il metodo funzioni sulle immagini dove l'associazione e robusta. Il risultato sulle brevi circoscrive il fallimento all'associazione con questo metodo e dominio di ricerca. Non identifica da solo il ruolo di WCS, profondita, flag di qualita o affollamento. La trasformazione indipendente delle pose brevi resta da verificare prima di usarla per ricomporre il nucleo saturo. Nessuna prova PixInsight.

Riproduzione su DSG-Shared: eseguire associa.py con la radice dei pacchetti ACS, e ripetere con --long-control per il controllo positivo. Il rapporto delle pose brevi e stato riprodotto byte per byte.