# BKL-046 · Acquisizione indipendente M51 per la verifica del colore Bayer

Tre CR2 Canon EOS 6D di M51, 45,3 s a ISO 800, sono stati riletti e verificati sulle impronte dell'acquisizione originale e del riscontro astrometrico Gaia. La query GAVO ha restituito spettri XP per 88 su 88 identificativi stellari richiesti. Tutti hanno 41 campioni finiti da 400 a 800 nm, incertezze finite non negative e integrali fotonici positivi negli intervalli di controllo 440–490 e 610–690 nm. Il campione comprende 68, 69 e 79 sorgenti nelle singole pose, con 58 presenti in tutte e tre. Gli identificativi Gaia sono disgiunti da quelli valutati in IC 1805 e M8–M20. [Catalogo GAVO Gaia XP](https://dc.g-vo.org/tableinfo/gdr3spec.spectra)

Le 58 stelle costituiscono un campione candidato. Servono ancora misure fotometriche RAW con esclusione fissata per saturazione, contaminazione e copertura, e una separazione delle stelle per la stima e la verifica dello zero. Le finestre rettangolari servono a verificare la disponibilità spettrale. La risposta ottica effettiva del sistema M51 resta da determinare. Zero avvii nativi e zero chiusure scientifiche.

Il VOTable è custodito sugli storage di progetto accanto alla query e al rapporto. `verifica.py` accetta `--sources`, `--packages` e un nuovo `--output` e verifica tutti gli ingressi tramite SHA-256 prima del confronto.
