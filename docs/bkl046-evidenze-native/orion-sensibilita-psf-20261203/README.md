# BKL-046 · Orion, sensibilità alla larghezza della PSF

Controllo offline sul centro e sulla zona periferica [2,0] per le due epoche SkyMapper da 100 s e le quattro esposizioni DECam. Si applica nei pixel nativi una gaussiana con varianza aggiuntiva calcolata dalla larghezza del nucleo già misurata sulle stelle comuni. Le immagini sono campionate sugli stessi punti WCS di ogni confronto. Si richiede almeno il 99% del peso della convoluzione su pixel utilizzabili nei quattro vicini bilineari, si applica il taglio Gaia e si usano gli stessi punti per i valori grezzi e sfocati. Il codice verifica prima conteggi e mediane del confronto originale.

| FWHM nominale | Centro dopo maschere e Gaia | Periferia dopo maschere e Gaia | Sottotessere appaiate |
| --- | ---: | ---: | ---: |
| Dati originali | 413 | 193 | 8 |
| 3,8″ | 359 | 136 | 8 |
| 4,5″ | 302 | 117 | 7 |

A 3,8″ il confronto sulle stesse otto sottotessere resta negativo al centro (mediane −0,905 e −0,952) e positivo in periferia (+0,786 in entrambe le epoche). Dopo la sottrazione del piano stimato per colonne escluse, le mediane diventano +0,500 e +0,488 al centro e +0,905 in periferia in entrambe le epoche. A 4,5″ manca una sottotessera per raggiungere il minimo di otto, quindi il riscontro omette le correlazioni.

Il test misura la sensibilità a un allargamento nominale del nucleo. Le larghezze iniziali derivano da due stelle al centro e una in periferia. Restano aperte la comparabilità della PSF estesa, la verifica empirica dopo convoluzione e l'origine del gradiente. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

Eseguire `verifica.py` con Python 3.12. Passare l'archivio coordinatore BKL‑046 su H:, la directory con Astropy 7.2.0 e NumPy 2.3.5, la directory con SciPy 1.18.1, il volume delle analisi precedenti e un nuovo JSON d'uscita.

