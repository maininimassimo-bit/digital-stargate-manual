# BKL-046 · Custodia degli originali residui v732

Sul commit di riferimento della PR #659 il controllo dell'albero remoto ha identificato 662 originali pubblicati e 46 ancora fuori dall'albero del repository. Il pacchetto di custodia su H: contiene quei 46 originali, il loro indice e la corrispondenza con i 708 oggetti della capsula storica. [Rilettura](riscontro.json)

La preparazione confronta gli SHA-256, le dimensioni e gli identificativi blob. Una seconda esecuzione, in un processo nuovo, ha verificato l'appartenenza esatta al pacchetto e tutti i byte in uscita. I 46 file contengono 831.756.224 byte prima della compressione. Qui è pubblicata la ricevuta, mentre gli originali residui restano custoditi su H:. Il trasferimento dei file residui richiede una destinazione e un perimetro di consegna definiti.

Per riprodurre la verifica, eseguire custodia.py con Python 3.12 in modalità verify, passando la capsula completa, il rapporto di copertura del commit indicato in riscontro.json e il pacchetto residuo. Nessuna prova nativa nuova, nessuna attivazione e nessuna chiusura scientifica. [Lotto v731](../bkl046-conoscenza-registri-v3-v6-v731/README.md)