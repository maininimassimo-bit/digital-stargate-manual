# BKL-046 · Orion con epoche comuni, WCS e maschere

Ricostruzione delle mediane dalle immagini originali. I controlli delle impronte, del WCS immagine–maschera, dei quattro pixel del campionamento bilineare e delle posizioni Gaia alla data di ogni esposizione precedono la misura. Il codice riproduce le mediane delle 16 sottotessere centrali e di tutte le 9 zone periferiche del confronto precedente. Per ciascun nuovo caso, la maschera comune comprende le esposizioni storiche, quattro immagini DECam e l'eventuale nuovo FITS SkyMapper. Si confrontano solo gli stessi indici delle sottotessere con almeno otto campioni in entrambe le regioni.

| Epoca aggiunta | Zona | Campioni centro / periferia dopo Gaia | Sottotessere | Spearman grezzo centro / periferia | Residui centro / periferia |
| --- | --- | ---: | ---: | ---: | ---: |
| 2016 · 100 s | [2,0] | 413 / 193 | 8 | −0,964 / +0,857 | +0,690 / +0,690 |
| 2019 · 5 s | [1,0] | 412 / 190 | 8 | −0,774 / +0,774 | +0,381 / +0,976 |
| 2019 · 5 s | [1,2] | 412 / 189 | 9 | −0,325 / +0,917 | +0,825 / +0,900 |
| 2019 · 5 s | [2,0] | 412 / 198 | 8 | −0,774 / +0,881 | +0,381 / +0,833 |

Ogni valore riassume con una mediana quattro confronti SkyMapper–DECam. I residui sono calcolati sottraendo, in ogni colonna esclusa, il piano stimato sulle altre colonne. La seconda epoca da 100 s riproduce l'inversione grezza nella zona disponibile. Dopo la sottrazione del piano entrambe le regioni hanno correlazione positiva, con la stessa mediana in questo campione. Il controllo da 5 s riproduce il cambio di segno centrale nelle tre zone. Le esposizioni e le sottotessere sono riutilizzate, quindi il risultato resta descrittivo. L'origine del gradiente e la comparabilità della PSF restano aperte. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

Eseguire `verifica.py` con Python 3.12, Astropy 7.2.0 e NumPy 2.3.5. Passare l'archivio coordinatore BKL‑046 su H:, la directory dei pacchetti Python, un nuovo JSON di uscita, il volume delle analisi precedenti, la cartella dei nuovi FITS e una directory temporanea scrivibile. Il codice verifica il campionatore storico e le impronte delle sorgenti. Eseguire poi `residui.py` con il JSON precedente, gli script dei fascicoli gradienti appaiati e ripetibilità delle epoche, e un nuovo JSON di uscita.

