# BKL-046 MARS · Fondo diagonale e localizzato sulle pose ZTF

Il collaudo usa i FITS e le maschere DQ originali di Orion e M20. Confronta riquadri di 17, 33 e 65 pixel su una griglia singola, quattro fasi orizzontali e sedici fasi bidimensionali. Il valore al centro misura il campionamento geometrico. La mediana sul supporto comune misura anche l'attenuazione introdotta dal riquadro.

Per le onde diagonali da 64 pixel, il campionamento dei centri conserva almeno il 99,5% dell'escursione. Con sedici fasi le mediane conservano almeno il 94,5% con riquadri da 17 pixel, il 78,8% con quelli da 33 e il 25,0% con quelli da 65. In questi casi aumentare le fasi non recupera il segnale attenuato dalla mediana.

Con perturbazione localizzata di sigma 96 pixel, il P99 nel settore più colpito misura 87,31 DN in Orion e 86,47 DN in M20. Nello stesso caso l'escursione globale P95–P05 misura rispettivamente 0,027 e 0,033 DN. Il controllo per il tentativo nativo deve quindi conservare misure globali e settoriali, più scale e la copertura effettiva delle maschere. Le fasi sovrapposte non costituiscono campioni indipendenti.

La replica ha prodotto gli stessi byte. Il rapporto completo è archiviato su H: con impronta riportata nella sintesi. I dati descrivono iniezioni note e non fissano tolleranze native. Nessuna esecuzione PixInsight, richiesta R4 o chiusura scientifica.