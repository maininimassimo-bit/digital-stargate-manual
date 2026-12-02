# BKL-046 · NGC 1850 · vicine risolte da HST v691

Ricerca offline intorno alla stella Gaia DR3 4661271076597871488 nelle tre esposizioni WFC3/UVIS2 del 2010. La posizione Gaia è propagata all'epoca di ogni esposizione. La ricerca usa il WCS SCI, picchi fra 0,17″ e 1,55″, apertura di 1,55 pixel e una soglia di cinque sul rapporto segnale/rumore calcolato con ERR diagonale. Le associazioni tra filtri richiedono accordo entro 0,09″.

| Distanza dal bersaglio | F502N, flusso relativo | F656N, flusso relativo | F673N, flusso relativo |
| --- | ---: | ---: | ---: |
| 0,64″ a sud | 7,65% | sotto soglia | 6,37% |
| 1,18–1,20″ a ovest | 6,90% | 8,04% | 8,39% |
| 1,38–1,40″ a sud-ovest | 6,28% | 10,03% | 10,66% |

Le percentuali sono misure di apertura relative al bersaglio nella stessa esposizione. Sono flussi HST e non contaminazioni previste nel fit MUSE. I tre picchi ricorrenti fra filtri sono più vicini dei tre massimi MUSE misurati in v690. Il prossimo fit congiunto può ora imporre le posizioni ricavate da HST, in particolare quella a 0,64″.

## Picco isolato in F656N

Il picco est a 1,29″, pari a 1,92 volte il flusso del bersaglio nella stessa apertura, compare oltre soglia soltanto in F656N. Una ricerca entro 2,25 pixel dalla posizione prevista in tre esposizioni F656N del 2015 ha prodotto rapporti segnale/rumore massimi di 1,43, 2,55 e 1,19, contro 38,45 nel 2010. Vi sono 15, 4 e 8 aperture ammissibili negli ingressi del 2015. Il segnale del 2010 non si ripete e resta escluso dalla lista delle tre sorgenti confermate in più filtri. La prova non distingue da sola un artefatto da un evento variabile.

## Sensibilità e riproduzione

Per ogni filtro sono state tentate 72 iniezioni per livello di flusso, distribuite fra 0,20″ e 1,40″, con profilo gaussiano di sigma 0,85 pixel. A livello 10% si recuperano 68/68 prove utilizzabili in F502N, 64/68 in F656N e 68/68 in F673N. A 5% i recuperi sono 23/68, 2/68 e 4/68. Il test condizionale al profilo e ai pixel validi evidenzia una sensibilità limitata per compagne più deboli. Non fornisce un limite uniforme sul flusso di tutte le sorgenti irrisolte.

Eseguire cerca-vicine.py con la radice dell'archivio BKL-046 e il percorso dei pacchetti Python NumPy, Astropy e SciPy. Per verifica-f656n.py inserire la directory v691 come secondo argomento. I FITS archiviati su H: e il rapporto utilizzato per la ripetizione sono verificati tramite SHA-256. Due esecuzioni per ciascun controllo hanno dato JSON identici. Nessuna chiusura scientifica BKL-046.
