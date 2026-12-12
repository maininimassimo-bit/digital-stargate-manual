# Ricerca di una posa DECam di riferimento per i campioni saturi

Dalle sei pose v519 si prendono le coordinate celesti dei pixel con DQ 3 nel centro e nella fascia 16–64 pixel senza angoli. Il catalogo allargato restituisce nove pose da 15 s e sei da 30 s. Lo screening WCS delle estensioni non trova sovrapposizioni candidate per queste pose. I due prodotti da 50 s con sovrapposizione sono elaborazioni della stessa esposizione, non due riferimenti distinti.

Con il prodotto InstCal v1 da 50 s, il WCS FITS completo conferma 103 occorrenze pixel delle due pose lunghe sul CCD N31. Nel prodotto da 50 s rimangono 54 occorrenze con DQ 3 e 45 con DQ 4. Quattro hanno DQ zero nel singolo pixel e due hanno una finestra circolare DQ-zero di raggio 3 pixel. Nessuna ha una finestra circolare DQ-zero di raggio 8 o 16 pixel. Le occorrenze possono appartenere alla stessa sorgente. Nessun recupero di flusso o colore è stato misurato.

Il risultato vale per il catalogo interrogato e il candidato acquisito. I 45 prodotti da 52 s restano inventariati e non sono stati valutati qui. Le repliche di catalogo, geometria e confronto FITS coincidono.

[Archivio NOIRLab](https://astroarchive.noirlab.edu/)
