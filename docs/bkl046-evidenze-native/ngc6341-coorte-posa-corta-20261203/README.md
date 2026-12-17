# BKL-046 · NGC 6341 · Coorte selezionata dalla posa corta

Le 1.536 posizioni iniziali provengono dalla sola posa ACS/F606W da 5 s del 2002. Si prendono fino a 12 picchi per tessera dispari di 512 pixel. Le tessere pari servono ad adattare separatamente una correzione affine della WCS per ciascuna delle altre immagini. Le posizioni di prova vicine a una sorgente usata nella registrazione vengono rifiutate. La stessa funzione di centroide con controlli DQ, fondo, segnale e spostamento è applicata alle pose da 90 s del 2002 e da 7 s e 140 s del 2006.

| Stato nella posa da 90 s | Posizioni | Impronta univoca in entrambe le immagini 2006 | Centroide misurato in entrambe |
| --- | ---: | ---: | ---: |
| Centroide misurato | 1.085 | 800 | 312 |
| Centroide rifiutato | 442 | 380 | 44 |
| Impronta non univoca o assente | 9 | 6 | 2 |

Tutti i 44 casi con due centroidi nel 2006 avevano codice QUALITY nel 2002. Questo codice indica il rifiuto combinato per flag DQ, supporto dell'anello di fondo o valori non finiti. La categoria non identifica da sola la causa fisica. La selezione è distinta dalla lettura storica di 736 misure e 247 rifiuti. Il controllo riguarda la disponibilità di centroidi alla posizione prevista. Non prova l'identità assoluta tra epoche, il recupero del flusso del 2002 o la completezza dell'intero campo.

Due esecuzioni hanno prodotto byte identici. Riproduzione con verifica.py, passando nell'ordine le dipendenze NumPy 2.3.5 e Astropy 7.2.0, centroid_pilot.py, register_gaia.py, transfer.py, le directory FITS 2002 e 2006 e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. Le impronte dei quattro FITS e degli helper sono controllate dal codice, incluso register_gaia.py tramite centroid_pilot.py. Nessun avvio PixInsight e nessuna chiusura scientifica.
