# BKL-046 MGC — fondo additivo e guadagno spaziale

Sul FITS DECam r di Orione sono state sovrapposte due componenti note,
una additiva e una proporzionale al livello di segnale. La replica
dal FITS archiviato sul K: fisico ha prodotto un rapporto identico
byte per byte al calcolo da H:.

| Stimatore offline | Errore RMS additivo | Errore RMS moltiplicativo |
| --- | ---: | ---: |
| Piano robusto | 99,68–101,69% | 99,49–100,54% |
| Quadratica robusta | 103,77–105,17% | 105,11–107,23% |
| Mediane smussate, 128 px | 7,60–11,40% | 81,20–83,38% |
| Mediane smussate, 512 px | 52,57–60,60% | 92,45–94,08% |

Il controllo diretto delle iniezioni Float32 ricostruisce le due
componenti con un errore RMS inferiore allo 0,0014%. Le due forme
partono dallo stesso raster, ma la moltiplicazione per la scena reale
produce correlazioni spaziali di circa 0,012 e 0,068. Questa prova
quindi non copre il caso di mappe effettivamente collineari.
Il filtro da 128 px recupera la struttura additiva con il residuo
minore fra i quattro stimatori, ma proietta sul termine moltiplicativo
solo il 27,5–28,5% dell'ampiezza nota.

Il file di conoscenza e il registro v445 riconciliano il controllo
con l'asse DIFFUSE_BACKGROUND/2 e conservano i 25 assi aperti. Il
guadagno, i due livelli e le iniezioni sono simulati. Zero esecuzioni
PixInsight e zero chiusure scientifiche.
