# NGC 1850, correzioni di apertura e area per le bande Balmer di 617

L'esperimento conserva le dodici esposizioni, le maschere, i centri e gli stessi confronti con il continuo. Rilegge i conteggi originali prima di applicare l'area locale di pixel dal determinante del WCS SCI. La variazione relativa massima al dimezzamento del passo di derivazione e 1,50e-8. Il fattore medio d'area e da 0,97932 a 0,98008 rispetto a un pixel quadrato da 0,04 secondi d'arco. Questa normalizzazione comune si cancella nei contrasti. Il calcolo usa la mediana del fondo in unita native prima di pesare i pixel dell'apertura. [Pixel Area Maps STScI](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/pixel-area-maps)

La correzione di energia racchiusa interpola la tabella UVIS2 007 al raggio angolare equivalente di ciascuna apertura. E un confronto con i valori tabulati, senza stimare la PSF locale o il contributo delle ali all'anello del fondo. La calibrazione delle aperture piccole conserva l'incertezza da PSF e messa a fuoco. [Tabella UVIS2 007](https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/wfc3/data-analysis/photometric-calibration/uvis-encircled-energy/_documents/wfc3uvis2_aper_007_syn.csv)

| Banda | Esiti positivi | Scarto dopo le correzioni | Variazione rispetto alla prima analisi |
| --- | ---: | ---: | ---: |
| F487N | 0/30 | -18,88% a -4,31% | -0,35 a +3,08 punti percentuali |
| F656N | 0/20 | -22,23% a -13,30% | -0,42 a +0,63 punti |
| F657N | 8/20 | -4,07% a +7,20% | -0,56 a +0,95 punti |
| F658N | 0/20 | -12,77% a -3,92% | -0,66 a +0,82 punti |

Le correzioni non cambiano la conclusione fotometrica. Il fit mantiene invece aperti l'assorbimento stellare, il CTE e l'attribuzione delle componenti di riga. I prodotti FLC controllati per F487N, F467M, F656N e F658N non sono disponibili ai corrispondenti indirizzi del bucket pubblico STScI. La ricerca di altri prodotti CTE resta separata.

Due esecuzioni hanno prodotto lo stesso rapporto, SHA-256 9a2622cd9a5e80b1312c5e4d461e3ce2bf165000f4eb6cee86373088fa50424a. La tabella pubblica deve avere SHA-256 57dfa01d79a27d4dd16bb69ee03ecc7bd104c7b2df1ab8ca0b7f8ef450f311e2.

    python -B correggi.py DIRECTORY_TABELLA_UVIS2 DIRECTORY_CONFRONTO_PRECEDENTE nuovo-riscontro.json
