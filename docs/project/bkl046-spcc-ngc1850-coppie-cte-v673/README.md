# BKL-046 · NGC 1850 · Effetto della pipeline CTE su pose F656N abbinate

Sono stati misurati FLT e FLC delle stesse tre esposizioni GO-14174 del 2015. Per la più debole delle tre stelle, a 3 pixel, l'FLC contiene il 3,49%, il 3,72% e il 5,04% in più di segnale netto del FLT. Sulla seconda stella passa una posa, con +2,03%. Per la stella più brillante e per tutte le aperture da 5 pixel la coppia è respinta a causa di almeno un pixel DQ non nullo nell'apertura.

| Dataset | Posa | Gaia DR3 4661271076597871488 | Gaia DR3 4661271072268077952 |
| --- | ---: | ---: | ---: |
| ICZA01B0Q | 900 s | +3,49% | Esclusa |
| ICZA01B7Q | 1.050 s | +3,72% | Esclusa |
| ICZA01BBQ | 925 s | +5,04% | +2,03% |

## Metodo

Identità, geometria, proiezione delle posizioni, tempo, versione calwf3, flat, riferimento fotometrico e PHTRATIO coincidono entro ciascuna coppia. Le posizioni WCS risultano identiche alla precisione del calcolo. Gli header FLT riportano PCTECORR=PERFORM, gli FLC PCTECORR=COMPLETE. I FITS completi sono verificati per SHA-256 prima della lettura.

La misura usa la stessa apertura fisica e lo stesso sottoinsieme del fondo in entrambi i file. È ammessa solo un'apertura interamente DQ=0 in entrambi e almeno il 75% dell'anello comune pulito. Per ogni prodotto la mediana dell'anello è sottratta separatamente. La stima SNR controlla il segnale di ciascun prodotto usando l'approssimazione diagonale. Le percentuali riportano la risposta abbinata della pipeline, senza assumere che gli errori FLT e FLC siano indipendenti.

La differenza include l'elaborazione pixel CTE e l'uso del dark corretto della relativa diramazione. Le pose sono lunghe e con post-flash, a differenza dei FLT del 2010. L'effetto osservato resta pertanto specifico alle pose del 2015 e a F656N. La perdita differenziale del 2010 nei rapporti con F502N o F673N rimane da verificare. Nessun criterio scientifico chiuso.

## Riproduzione

Eseguire verifica.py con la radice delle evidenze, la cartella v673 e il percorso dei moduli Python già usati da v672. I file FLT sono elencati in ingressi.json, gli FLC sono gli stessi della prova v672. Due esecuzioni su DSG-Shared hanno restituito il medesimo JSON. I FITS restano archiviati su H.

[Modello CTE a livello di pixel WFC3](https://hst-docs.stsci.edu/wfc3dhb/chapter-6-wfc3-uvis-charge-transfer-efficiency-cte/6-4-the-pixel-based-model) · [Ricerca delle esposizioni v672](../bkl046-spcc-ngc1850-ripetizioni-v672/)
