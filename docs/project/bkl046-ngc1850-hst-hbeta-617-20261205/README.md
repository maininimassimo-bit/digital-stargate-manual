# NGC 1850, controllo Hubble nel campo di 617 attorno a H-beta

Il censimento MAST dei filtri esatti ha trovato un dataset scientifico pubblico F487N entro un grado da 617, IBCH01TUQ, e un FQ492N, IBCH01VCQ. Entrambi appartengono al programma HST 11923 e sono del 14 luglio 2010. Il controllo F656N WFC3/UVIS ha recuperato la nota posa IBCH01TTQ. La ricerca F486N non ha restituito record. [Ricerca HST MAST](https://archive.stsci.edu/hst/help/search_help.html) ? [Dati pubblici HST](https://archive.stsci.edu/missions-and-data/hst)

I due FITS WFC3/UVIS scaricati coprono la posizione Gaia di 617 in pixel e mostrano un picco coerente con quella posizione. In F487N la misura all'apertura nominale e di 1050,98 elettroni netti in 26 s, con rapporto segnale/rumore 31,17 calcolato dall'ERR diagonale e dal fondo locale. Le tre posizioni vicine fissate prima della misura hanno rapporti da 4,46 a 4,70 alle aperture nominali. In FQ492N l'apertura nominale di 617 non supera i criteri di qualita pixel. Un'apertura valida spostata di 0,68 pixel misura 1205,86 elettroni netti in 13 s. Il PHOTFLAM SCI di FQ492N e zero. I conteggi sono misure di banda in singole esposizioni e il vicino campo resta affollato.

F487N fornisce un controllo spaziale indipendente dalla scansione SALT Fabry-Perot. Per attribuire un flusso alla sola riga servono ancora calibrazione spettrale SALT, trattamento del continuo stellare, PSF e soluzione d'epoca. Il candidato SALT comune alle convenzioni nominali in aria e nel vuoto per H-beta e **113404, P201301120117.fits**. [Censimento SALT e banda](../bkl046-ngc1850-salt-archivio-617-20261205/README.md)

Le repliche di censimento e misura coincidono per SHA-256. I due FITS si possono riscaricare dai collegamenti in acquisizione-fits.json e sono fissati nel codice di misura. Per riprodurre le aperture usare NumPy 2.3.5 e Astropy 7.2.0 e il rapporto pubblico WFI dei vicini HST con lo SHA-256 richiesto.

    python -I -S -B censimento.py DIRECTORY_EXISTENTE nuovo-censimento.json fetch
    python -B misura.py DIRECTORY_FITS RAPPORTO_AFFOLLAMENTO_WFI nuova-misura.json
