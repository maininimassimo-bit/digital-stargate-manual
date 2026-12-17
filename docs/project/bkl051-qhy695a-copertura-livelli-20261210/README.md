# BKL-051 F06 — copertura dei livelli misurati

Il controllo usa il rapporto verificato del pilota e ricalcola l'analisi
dai 208 FITS delle due sessioni. Per ciascun livello divide il segnale
netto per il plateau osservato nel pilota e lo confronta con gli
intervalli definiti dai punti medi dei livelli nominali. Verifica
anche il limite lineare osservato nel pilota e conserva la differenza
media fra i frame di ciascuna coppia come diagnostica di illuminazione.
I risultati sono distinti per pieno campo e zona centrale.

Il collaudo ha prodotto una pendenza formalmente esatta da dodici
misure concentrate fra il 45% e il 46,1% del plateau, e ha segnalato
l'assenza di copertura. Ha inoltre respinto una misura oltre il limite
lineare e un manifesto incompleto. La copertura confermata rende il
rapporto esaminabile, ma non costituisce una calibrazione accettata.

Il comando accetta directory FITS, manifesto di acquisizione, piano,
rapporto pilota e nuovo file di uscita. Le opzioni --camera-id-sha256
e --pilot-sha256 legano le due identita' verificate. Il test usa dati
sintetici e non ha letto FITS reali di Eagle o avviato PixInsight.
