# NGC 1850, controllo del continuo per le bande Balmer di 617

Dodici esposizioni WFC3/UVIS2 del programma 11923, tutte del 14 luglio 2010. Il modello interpola tra due bande di appoggio usando i pivot UVIS2 STScI e i conteggi d'apertura al secondo scalati da PHOTFLAM. Il centro varia tra la posizione Gaia propagata e il pixel valido piu luminoso entro due pixel. Raggi da 1,55 a 10 pixel. Il calcolo richiede un nucleo interamente valido e almeno il 75% di pixel validi nel fondo. Le 90 combinazioni sono misurabili intorno a 617. [Calibrazione fotometrica UVIS](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/photometric-calibration/uvis-photometric-calibration.html)

- F487N, banda di H-beta. Tutte le 30 combinazioni danno uno scarto negativo rispetto ai proxy del continuo. Gli scarti vanno da -21,4% a -4,6%. A 8 e 10 pixel vanno da -11,0% a -4,6%.
- F656N e F658N. Tutte e 20 le combinazioni per banda danno uno scarto negativo, rispettivamente da -22,6% a -13,8% e da -13,5% a -3,3%.
- F657N. Gli scarti vanno da -4,8% a +7,7%, con 8 positivi su 20. A 8 pixel sono tutti negativi, a 10 tutti positivi.

Le quattro bande sono confronti fotometrici e includono l'effetto del continuo e dell'assorbimento stellare. Il calcolo non sottrae un profilo fotosferico, non applica correzioni di area, energia racchiusa o CTE, e non separa H-alfa da [N II]. I rapporti di scarto al rumore diagonale sono diagnostici e non propagano gli errori sistematici. Per piccoli raggi STScI documenta dipendenze da posizione, fuoco e variazioni orbitali. [Energia racchiusa UVIS](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/photometric-calibration/uvis-encircled-energy)

Il piano, i pivot, gli originali FITS e i risultati sono legati per SHA-256. Due passaggi del verificatore hanno prodotto lo stesso rapporto consolidato, SHA-256 d2ddd4cb24605e2a6d5ca8c4c4dac0c1aacd0defcf4e83809c21e3afd58c4d0a. I collegamenti pubblici per i dodici FITS sono in acquisizione.json.

    python -B misura.py DIRECTORY_FITS_E_METADATI nuovo-riscontro.json
