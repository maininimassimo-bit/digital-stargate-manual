# BKL-046 · Intervalli fotometrici F656N su NGC 6440 v710

La prova trasferisce i parametri v709 da 30 Doradus a NGC 6440, con verifica esplicita di zero ID Gaia comuni fra i cataloghi selezionati. Le prime quattro visite del programma HST 13410 sono state individuate nel censimento v666. Per ciascuna visita è stata scelta la prima esposizione individuale F656N per nome radice, risolta dal catalogo pubblico dei prodotti STScI. I FITS interi confermano quattro pose WFC3/UVIS di 934 s in quattro date distinte. Il piano scelto e le coppie sono stati congelati prima dell'analisi dei pixel. [Dati e riduzione WFC3 STScI](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis) · [Manifesto](ingressi.json)

La ricerca Gaia DR3 restituisce 14.956 sorgenti, di cui 4.464 superano magnitudine, qualità astrometrica e isolamento. I conteggi appaiati si riducono a 107 e 100 dopo il primo filtro fotometrico, quindi a 54 e 47 con stamp utilizzabile per il profilo e il confronto tra metodi.

| Date, ottobre 2013 | Sorgenti fotometriche comuni | Stamp per zero point / profilo / verifica | Esito |
| --- | ---: | ---: | --- |
| 20 e 22 | 107 | 15 / 20 / 19 | Zero point e verifica sotto il minimo di 20 |
| 23 e 25 | 100 | 14 / 17 / 16 | Addestramento del profilo sotto il minimo di 20 |

I conteggi per blocco precedono la soglia S/N e la stima di ampiezza. Come da protocollo, il verificatore non calcola copertura o punteggio d'intervallo su gruppi insufficienti. Il campo è indipendente da 30 Doradus. La copertura dei modelli congelati resta da misurare su un insieme con più stelle utilizzabili nei tre gruppi. Le alte densità nel catalogo a cono non garantiscono supporto fotometrico comune. [Parametri v709](../bkl046-f656n-30dor-intervalli-profilo-v709/riscontro.json) · [Riscontro](riscontro.json)

Per riprodurre, passare a verifica.py la radice dell'archivio BKL-046 e il percorso dei pacchetti Python di v708. Conservare il catalogo grezzo e i quattro FITS in H: accanto al manifesto. Due esecuzioni hanno prodotto lo stesso JSON. Nessuna prova nativa e nessuna chiusura scientifica.