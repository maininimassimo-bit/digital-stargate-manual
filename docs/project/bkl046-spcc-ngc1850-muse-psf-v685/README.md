# BKL-046 · NGC 1850 · estrazione MUSE con profilo stellare v685

Controllo offline sullo stesso cubo MUSE e sulla stessa coppia Gaia DR3 4661271076597871488 / 4661271072268077952 di v684. Il doppio rapporto divide il colore della prima stella per quello della seconda.

| Colore | MUSE da aperture v684 | MUSE da profilo v685 | HST/MUSE v685 − 1 |
| --- | ---: | ---: | ---: |
| F502N/F656N | 0,9188–0,9268 | 0,9241–0,9622 | −6,62% … −1,42% |
| F673N/F656N | 1,0862–1,1087 | 1,0926–1,1332 | −9,37% … −4,85% |

La stessa direzione dello scarto persiste in tutti e cinque i modelli di estrazione. L'estremo superiore di entrambi i doppi rapporti MUSE corrisponde al fondo quadratico. Per F673N/F656N lo scarto non si annulla con la sola sostituzione delle aperture con un profilo stellare cromatico e fondo locale. Gli intervalli esplorano la sensibilità al modello e ai dodici scenari HST v681, senza rappresentare intervalli di confidenza.

## Metodo

Il profilo circolare Moffat si adatta separatamente in ogni banda alla mediana dei piani del cubo intorno al filtro. Raggio del fit 0,8″, 1,05″ o 1,25″. Si varia l'esponente di Moffat fra 2,5 e 3,5 e il fondo fra un piano e una superficie quadratica. Dalla forma così stimata si ricava l'ampiezza per singolo piano spettrale con pesi di varianza inversa. Cinque modelli comuni hanno copertura della risposta ≥99,5%, flussi positivi e parametri di forma interni ai vincoli. Le FWHM risultano 0,698–0,722″ in F502N, 0,631–0,643″ in F656N e 0,603–0,637″ in F673N.

Il confronto è fra estrazioni correlate dallo stesso cubo. Il modello include una sola sorgente esplicita e un fondo locale, quindi resta da verificare la contaminazione con un fit congiunto o uno spettro indipendente. Anche la differenza di epoca HST–MUSE richiede un controllo separato. Nessuna chiusura scientifica BKL-046.

## Riproduzione

Passare a estrai-psf.py la radice dell'archivio BKL-046 e il percorso delle dipendenze Python NumPy, Astropy e SciPy. Lo script verifica le impronte del codice e del rapporto v684, riusa l'integrazione fotonica v684 e verifica gli ingressi FITS, la registrazione e le risposte. Due esecuzioni hanno prodotto lo stesso JSON byte per byte.
