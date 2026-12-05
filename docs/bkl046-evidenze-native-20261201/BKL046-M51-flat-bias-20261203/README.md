# BKL-046 · Flat e pose brevi EOS 6D per M51

Dall'archivio originale fissato sono stati acquisiti tre flat di 0,6, 0,4 e 0,5 s e due CR2 classificati dall'autore come bias. L'EXIF dei due bias indica 0,2 s. Tutti i file risultano Canon EOS 6D, ISO 800, con la stessa geometria RAW RGGB usata per M51. Ogni estrazione è vincolata alla revisione HTTP e verificata contro lunghezza, CRC ZIP e SHA-256. [Archivio dell'autore](https://amor.cms.hu-berlin.de/~rodrigus/datasets.html)

Le differenze fra flat sono normalizzate per intensità su 260 regioni per coppia e per canale. Usando la differenza delle due pose brevi come stima del rumore di base, le sei mediane di guadagno condizionale vanno da **0,771 a 0,778 elettroni/DN**. La dispersione robusta per posa della coppia breve è 6,29 DN nei due canali. Il rapporto conserva livelli medi e quantili di tutte le coppie.

Il guadagno è un'indicazione di lavoro. Le pose brevi hanno tempo di esposizione finito e la serie di flat copre un intervallo ristretto di segnali. Restano da verificare la linearità su un intervallo più ampio, il rumore di lettura a esposizione minima e il trasferimento della stima ai flussi stellari. Zero avvii di PixInsight e zero chiusure scientifiche.

I cinque CR2 e la ricevuta sono conservati sugli storage fisici. `acquisisci.py` riusa il lettore di intervalli già fissato. Il replay offline richiede `--sources`, `--originals`, `--packages`, `--vc` e un nuovo `--output`.
