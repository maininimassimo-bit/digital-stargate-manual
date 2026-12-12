# BKL-046 · Larghezza delle sorgenti compatte in N11B

La diagnostica usa le due visite HST ACS e la traslazione già congelata. Seleziona i 50 picchi locali più forti di F550M nella visita 01. Su ogni immagine misura la stessa posizione con una gaussiana ellittica e un fondo planare, entro cinque pixel, senza interpolare le immagini. Richiede peso WHT positivo, accordo del centro, limiti di forma e residui compatibili con una sorgente compatta. L'uscita riporta FWHM minore, maggiore e media geometrica in arcosecondi, con RMS normalizzato del fit.

| Banda | Visita 01 | Visita 02 |
| --- | ---: | ---: |
| F550M | 0,126″ (22) | 0,106″ (20) |
| F658N | 0,118″ (10) | 0,101″ (8) |
| F660N | 0,109″ (17) | 0,122″ (9) |
| F814W | 0,114″ (17) | 0,109″ (13) |

Ogni cella indica la mediana delle larghezze e il numero di sorgenti accettate. Solo due sorgenti passano in tutte e otto le immagini. Le mediane calcolate su campioni diversi servono a diagnosticare possibili differenze, ma servono più sorgenti abbinate per stimare un kernel empirico. La diagnostica non verifica saturazione o profili PSF stellari con un catalogo indipendente. Nessuna correzione PSF è stata applicata al contrasto Hα.

Lo script accetta directory di uscita, runtime Astropy/NumPy, directory SciPy e radice dell'archivio fisico. Gli ingressi e la traslazione sono vincolati alle impronte del [confronto precedente](../n11b-acs-allineamento-visite-20261203/).
