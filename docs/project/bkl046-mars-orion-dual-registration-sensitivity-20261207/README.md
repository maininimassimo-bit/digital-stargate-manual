# BKL-046 — Valutatore candidato Orion con due inviluppi di registrazione

Il valutatore conserva le aperture da 3 e 7 pixel e i livelli di registrazione del criterio precedente. Per ciascun livello affianca il limite storico e il massimo empirico delle prove estese fino a quel livello. Mantiene l'arrotondamento per eccesso al primo livello storico applicabile e rifiuta l'estrapolazione oltre 0,10 pixel.

Il confronto distingue tre esiti. Un residuo può rimanere entro entrambi gli inviluppi, superare soltanto quello storico e richiedere revisione, oppure superarli entrambi. A 0,10 pixel e con apertura da 7 pixel, per esempio, il residuo sintetico di 0,150 punti percentuali è sopra il limite storico di 0,147331 e dentro quello esteso di 0,160525. Il valutatore conserva la classificazione originaria e segnala esplicitamente la sensibilità alla griglia.

Il collaudo con 13 casi sintetici copre i tre livelli in cui si osserva la divergenza, l'uguaglianza a ciascun limite, la registrazione fuori dominio e gli ingressi incompleti o non validi. Due esecuzioni hanno prodotto gli stessi byte. PSF e fondo restano esiti distinti. Il valutatore M20, il coordinatore e il launcher operativo sono esterni a questa modifica. Il pacchetto è candidato per revisione e le soglie native restano da approvare.

Per riprodurre, passare a valuta-orion.py il JSON delle regole candidate precedenti, il loro sorgente valuta.py, il riscontro della prova a 32 direzioni e una nuova directory di uscita. I tre ingressi sono vincolati per SHA-256. [Regole candidate precedenti](../bkl046-mars-orion-m20-candidate-review-rules-20261207/README.md) · [Prova a 32 direzioni](../bkl046-mars-registration-interleaved-angles-20261207/README.md)
