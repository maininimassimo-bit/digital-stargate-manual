# BKL-051 F06 · Provenienza dei tempi di posa

LastExposureStartTime del connettore QHY esaminato legge l'UTC dell'host quando il client richiede la proprietà. Per F06 il nuovo controllo richiede eventi dichiarati da un monitor fisico indipendente, agganciati all'orologio monotono QPC della sessione con coppie di limiti prima e dopo la lettura del contatore. Il controllo limita la mappatura con un intervallo di frequenze e rifiuta ancore incompatibili o eventi fuori dalla loro copertura.

Ogni intervallo è associato a sessione, blocco, slot, nome originale e SHA-256 integrale del fotogramma. Il controllo confronta l'intero intervallo di inizio e fine con la telemetria, verifica la durata e lega fine posa precedente e inizio prima posa. Gli istanti di chiamata, ritorno e immagine pronta vincolano l'ordine sul PC. Il controllo valuta la coerenza dei registri dichiarati. L'autenticazione del monitor, delle attestazioni e dei file originali resta nel percorso di qualifica.

Per il banco sono stati usati tutti i 240 slot congelati e 40 pause appaiate. Con i limiti sintetici di 1 ms e 4 ppm, la larghezza massima dell'intervallo di un estremo è 0,127401 ms e quella della pausa è 0,254801 ms. I dodici rifiuti coprono fra l'altro il timestamp ASCOM, l'ora di ritorno della chiamata scambiata per l'inizio, l'attestazione o l'hash del frame diversi, un intervallo troppo ampio anche quando il suo centro è plausibile e la manomissione dei limiti dichiarati. Tolleranza e limite di deriva sono argomenti esterni al testimone. I valori del banco non sono limiti di produzione.

Lo script riceve nell'ordine il CSV del roster, il JSON di telemetria, il JSON degli eventi e il percorso del rapporto. Richiede anche --tolerance-us e --rate-error-ppm, da ottenere dal piano revisionato. Il file di test produce i registri sintetici; il verificatore non genera eventi di una camera. I due rapporti definitivi coincidono byte per byte con SHA-256 e9e2c15c993932565d165aeeab684f31ac6ea9a9327dd41be4b47f24beec59a0. Nessuna modifica al piano congelato, acquisizione reale o ammissione R4.

[Analisi del timestamp ASCOM](../bkl051-f06-qhy695a-contratto-ascom-statico-20261204/README.md)
