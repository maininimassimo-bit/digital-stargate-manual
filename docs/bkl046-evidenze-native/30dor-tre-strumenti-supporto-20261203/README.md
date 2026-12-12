# BKL-046 · Supporto comune WFPC2, WFC3 e DeMCELS a 30 Doradus

La verifica riproduce il supporto WFPC2 senza sfocatura e le misure di copertura WFC3 già archiviate. Per tutte le 16 coppie fisse WFC3 applica la stessa griglia, il veto Gaia, la soglia del 50% sia in apertura sia in anello e l'intersezione con le due pose WFPC2 e le due tessere DeMCELS.

Solo la posizione MUSE [224,288] supera la soglia, per 11 coppie WFC3 su 16 a ciascuno dei due raggi. Senza sfocatura tutte le 22 combinazioni valide danno contrasto locale positivo nelle due pose WFPC2 e nelle due pose WFC3, negativo in entrambe le tessere DeMCELS. Il contrasto è la media in apertura meno la mediana dell'anello, misurate sugli stessi punti per tutti gli strumenti. Le combinazioni condividono esposizioni e aperture.

| Sfocatura nominale | Casi utilizzabili su 192 | Migliore frazione minima tra apertura e anello |
| --- | ---: | ---: |
| 0″ | 22 | 51,8% |
| 1,5″ | 0 | 40,2% |
| 2,5″ | 0 | 36,0% |
| 3,5″ | 0 | 35,1% |

L'esito mostra un disaccordo locale su supporto appaiato. Rimane da verificare che persista con PSF misurate, scale fotometriche controllate e su altre aperture. La sfocatura nominale è solo una verifica di sensibilità. Non è stato eseguito PixInsight.

Per riprodurre passare a confronta.py una cartella di uscita, il runtime Python con Astropy e NumPy, la cartella dei pacchetti SciPy e la radice dell'archivio coordinatore. Gli script di origine sono vincolati per SHA‑256.
