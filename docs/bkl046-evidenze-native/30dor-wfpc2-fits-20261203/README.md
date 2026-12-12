# BKL-046 · 30 Doradus, verifica delle due pose WFPC2

Le immagini FLT MAST u5bd0305r e u5bd0306m appartengono alla stessa visita HST 8163 del 29 marzo 2000, entrambe con filtro F656N e integrazione di 400 s. Gli HDU SCI, DQ ed ERR coprono quattro chip. La misura usa il WCS SCI, DQ zero, ERR finito e positivo e la maschera Gaia del protocollo già fissato. I FITS originali con le impronte del download sono conservati su H:. [Archivio HST MAST](https://archive.stsci.edu/missions-and-data/hst)

Delle tre aperture geometriche candidate, solo quella centrata sul pixel MUSE [224,288] supera il 50% di supporto sia in apertura sia in anello nelle due pose, a entrambi i raggi. Il supporto in anello è 81,1%. Il segnale medio dopo sottrazione della mediana dell'anello è 0,05370 e 0,05522 conteggi/s a 3″, e 0,05100 e 0,05312 conteggi/s a 5″. Le altre due aperture candidate si fermano al 45,8% e al 41,3% di copertura nell'anello.

La misura caratterizza il supporto e la ripetibilità locale nella stessa visita WFPC2. Restano da verificare i campioni in comune con WFC3 e DeMCELS, la PSF, le passabande e la scala fotometrica. Nessuna prova nativa e nessuna chiusura scientifica.

Per riprodurre usare copertura.py con la cartella dei FITS, il runtime Python con Astropy e NumPy, la cartella dei pacchetti SciPy e la radice dell'archivio coordinatore. La verifica rilegge le impronte dei FITS, del protocollo, del catalogo Gaia e del rapporto MUSE.
