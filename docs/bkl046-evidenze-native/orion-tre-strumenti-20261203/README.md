# BKL-046 · Orion, confronto appaiato tra Pan-STARRS1, SkyMapper e DECam

Controllo offline sul centro e sulla zona periferica [2,0]. Usa due esposizioni SkyMapper da 100 s, quattro esposizioni DECam e un'esposizione Pan-STARRS1 r. Ogni regione usa lo stesso insieme di punti per tutte le immagini, dopo WCS, maschere, peso Pan-STARRS1 e taglio Gaia. L'incrocio tra regioni conserva gli stessi indici delle sottotessere, con almeno otto campioni per sottotessera. Il codice riproduce prima i conteggi e le mediane del confronto originale SkyMapper–DECam.

| Coppia | Centro grezzo → residui | Periferia grezza → residui |
| --- | ---: | ---: |
| Pan-STARRS1 / SkyMapper | +0,726 → +0,536 | +0,190 → +0,786 |
| Pan-STARRS1 / DECam | −0,643 → +0,310 | +0,619 → +0,810 |
| SkyMapper / DECam | −0,976 → +0,298 | +0,833 → +0,905 |

Valori mediani delle correlazioni di Spearman tra le coppie disponibili. I residui sono calcolati sui dati esclusi dalla stima del piano per colonne. L'epoca Pan-STARRS1 MJD 55910.41125 conserva 341 punti al centro e 175 in periferia, con otto sottotessere appaiate. La prima epoca conserva una sola sottotessera appaiata e la loro intersezione nessuna. Lo stack centrale, che riutilizza osservazioni dello stesso programma, è un riscontro aggiuntivo su 16 sottotessere e riproduce il segno delle correlazioni grezze.

Al centro la direzione del gradiente grezzo di Pan-STARRS1 è circa 189° sul cielo, rispetto a 204–207° per SkyMapper e 29–33° per DECam. In periferia la direzione Pan-STARRS1 differisce da entrambe. Il confronto identifica l'accordo centrale fra due strumenti sui campioni disponibili. Restano aperte l'origine fisica o strumentale del gradiente, la comparabilità delle riduzioni e una seconda epoca Pan-STARRS1 con supporto sufficiente. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

Eseguire `verifica.py` con Python 3.12. Passare l'archivio coordinatore BKL‑046 su H:, la directory con Astropy 7.2.0 e NumPy 2.3.5, un nuovo JSON d'uscita, il volume delle analisi precedenti, la cartella con le epoche SkyMapper aggiuntive e una directory temporanea scrivibile. Il codice fissa le impronte del controllo WCS, dei campioni Pan-STARRS1 e del fit planare.

