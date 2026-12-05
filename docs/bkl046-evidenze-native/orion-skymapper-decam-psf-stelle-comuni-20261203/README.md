# BKL-046 · Nucleo della PSF su stelle comuni di Orion

Misura nei pixel nativi delle due esposizioni SkyMapper r da 100 s e delle quattro esposizioni DECam r già usate per il confronto appaiato. L'analisi usa posizioni Gaia propagate all'epoca di ogni esposizione. Le stelle candidate hanno magnitudine G tra 12 e 19 e distanza dalla sorgente catalogata più vicina di almeno 10″. Il fit misura il FWHM del nucleo con una gaussiana circolare e un fondo planare in un raggio di 4,5″. Una maschera non nulla nel nucleo, un supporto insufficiente o un rapporto picco–fondo troppo basso escludono la misura.

| Regione | Candidate | Stelle accettate in tutte le sei immagini | FWHM SkyMapper | FWHM DECam |
| --- | ---: | ---: | ---: | ---: |
| Centro | 5 | 2 | 2,74–3,13″ | 1,44–1,99″ |
| Zona [2,0] | 12 | 1 | 2,72–3,13″ | 1,46–2,02″ |

Gli intervalli coprono le singole misure sulle stelle comuni. In entrambe le regioni il nucleo SkyMapper è più largo nelle misure disponibili. Il JSON conserva le misure e i motivi delle esclusioni per ogni esposizione. Il campione di tre stelle è troppo ridotto per qualificare una PSF di campo, le ali o un kernel di omogeneizzazione. Il controllo misura una differenza strumentale da trattare prima di attribuire i gradienti alla sola morfologia del cielo. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

Eseguire `verifica.py` con Python 3.12. Passare l'archivio coordinatore BKL‑046 su H:, la directory locale con Astropy 7.2.0 e NumPy 2.3.5, la directory con SciPy 1.18.1, il volume delle analisi precedenti e un nuovo JSON d'uscita. Il codice verifica il campionatore storico, usa le esposizioni e maschere con le impronte già archiviate e conserva il riscontro per stella.

