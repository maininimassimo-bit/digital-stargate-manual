# BKL-046. Copertura Bayer di IC 1805 con residui vettoriali misurati

Rilettura delle 38 pose e dei RAW di riferimento. Le posizioni sono ricavate dai due reticoli verdi originali. Il fit affine usa soltanto le regioni di stima. Le associazioni stellari di verifica restano quelle congelate. Lo script riproduce le norme del residuo pubblicato e conserva la direzione dello scarto e l'indice della posa. Calcola i pesi di area per le quattro celle periodiche e le due metà, usando prima le posizioni previste e poi gli spostamenti misurati. Il calcolo nominale coincide con il rapporto precedente per ciascuna stella.

| Larghezza deposito | Almeno 2 contributi effettivi in tutte le celle, previsto | Stesso criterio, misurato | Perdono / acquistano la soglia |
|---|---:|---:|---:|
| 1,00 px | 71/72 | 72/72 | 0 / 1 |
| 0,70 px | 66/72 | 63/72 | 5 / 2 |

Nessuna delle 72 stelle ha una cella senza contributi nei due scenari. Il conteggio effettivo distingue fra celle comunque coperte e celle in cui una posa domina. Il deposito da 0,70 pixel risulta più sensibile alla direzione reale degli scarti. Il limite indipendente sui pesi calcolato in precedenza rispondeva alla domanda di una garanzia per perturbazioni arbitrarie. Questa prova quantifica soltanto ciò che accade con una geometria ricavata dai centroidi misurati.

Le pose, il riferimento e lo stimatore dei centroidi sono condivisi. Il risultato include il contributo degli errori di centratura e ignora difetti, bordi e rumore dei pixel. Il deposito è quadrato e i pesi sono geometrici. Due contributi effettivi è una soglia diagnostica. Restano aperti i pesi effettivi e l'operatore nativo, con zero chiusure scientifiche e zero avvii di PixInsight.

Riproduzione su DSG-Shared con Python 3.12, NumPy 2.3.5, rawpy 0.25.1 / LibRaw 0.21.4 e Microsoft.VCLibs.140.00.UWPDesktop x64. Passare a misura.py, nell'ordine, protocollo.json, la cartella BKL046-CFA-IC1805-copertura-v1, riscontro.json di BKL046-IC1805-pesi-copertura-v1, le cartelle BKL046-CFA-IC1805-v1 e BKL046-CFA-IC1805-stelle-v1, riscontro.json di BKL046-CFA-IC1805-verdi-v1, rawpy-wheel e la directory UWPDesktop, le dipendenze BKL046-ACS-WFC-runtime-7.2.0 e un nuovo percorso di rapporto. Impostare OPENBLAS_NUM_THREADS=1.
