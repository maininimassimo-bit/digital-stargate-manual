# BKL-046 — Ricostruzione dell'interpolazione XNML spaziale

Ho confrontato 54 combinazioni di kernel, coordinate e bordi sui campioni PixInsight build 1706 di un caso di sviluppo. Per il kernel selezionato ho poi confrontato nove coppie di prolungamenti ai bordi orizzontale e verticale. I rapporti conservano le classifiche e gli errori rispetto ai campioni nativi.

La ricostruzione applica a ciascun pixel la scala e l'offset letti dall'XNML. Il modello meglio aderente usa una B-spline cubica separabile, coordinate di griglia x/8 e y/8 e due trattamenti ai bordi. In verticale estende il valore all'estremo. In orizzontale riflette gli indici ripetendo il valore estremo. Con il prolungamento all'estremo su entrambi gli assi, i campioni interni coincidevano entro 1,2e-16 ma le sette colonne finali mostravano un errore massimo di 1,53e-5 nel caso di sviluppo.

La regola selezionata sul solo caso combinato PSF ha prodotto un errore massimo di **1,39e-16** su tutte le 16 immagini archiviate, pari a 1.048.576 campioni. Gli altri casi includono sette modelli con almeno una griglia variabile. Le prove riusano lo stesso campo sintetico e geometria 256 × 256 con griglie Float32 32 × 32. Il risultato è una ricostruzione empirica riproducibile di questi file. Restano da verificare altre geometrie, altri fattori di scala e dati indipendenti.

Il verificatore richiede NumPy 2.3.5 e riceve la directory degli archivi storici, il [verificatore spaziale v649](../bkl046-ln-spaziale-v649/verifica.py), il [verificatore affine v648](../bkl046-ln-consumatore-v648/verifica.py), la directory del runtime Python con NumPy e il percorso di un nuovo JSON.

[Riscontro](riscontro.json) · [Verificatore](verifica.py)
