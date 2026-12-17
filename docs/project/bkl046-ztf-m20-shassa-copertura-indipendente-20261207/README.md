# BKL-046 · Copertura SHASSA sulle aperture ZTF di M20

Le stesse posizioni WCS delle aperture ZTF sono state proiettate sulle mappe H-alfa SHASSA 119 e 153 con continuo sottratto. Il controllo esclude i pixel BLANK e distingue il numero di celle ZTF dal numero di pixel SHASSA distinti. La griglia da 64 pixel riproduce le aperture del rapporto precedente.

A 16 pixel la mappa 153 copre tutte le celle ZTF delle sei aperture, con 25–167 pixel SHASSA distinti per apertura e mediane da 49,25 a 56,80 Rayleigh. La mappa 119 non fornisce alcun pixel valido nelle aperture; i punti risultano nell'immagine, nella zona BLANK. La sovrapposizione fra le due mappe è quindi zero. La 153 offre un riferimento morfologico indipendente in H-alfa. Per confrontare i flussi ZTF r serve un riferimento in banda compatibile e una calibrazione fra gli strumenti.

Riprodurre con OPENBLAS_NUM_THREADS=1: python -I -S -B proietta.py <radice-archivi> <directory-temporanea> <nuovo-rapporto>. Due esecuzioni hanno prodotto byte identici. Le impronte dei FITS SHASSA e dei rapporti di partenza sono fissate nel codice.