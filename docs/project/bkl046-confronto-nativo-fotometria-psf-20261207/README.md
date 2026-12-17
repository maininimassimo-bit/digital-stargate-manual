# BKL-046 · Parametri di riferimento per la fotometria nativa

Il pacchetto vincola una PSF empirica e la calibrazione per ogni visita delle quattro di Orione e delle dieci di M20. Il verificatore rilegge i FITS, verifica l'impronta della PSF, il suo supporto e la normalizzazione, confronta la FWHM con la fonte fotometrica e controlla che lo zero point corrisponda al campo MAGZP dell'immagine. Registra rumore, guadagno, saturazione e parametri di estrazione ripresi dal calcolo di riferimento. Per Orione la fonte fotometrica è il log ZTF; per M20 è il rapporto di profondità vincolato dal controllo precedente.

Per riprodurre usare python -I -S -B fissa-parametri.py <radice-fonti> parametri.json --verify, dalla radice con gli archivi scientifici e il runtime Astropy/NumPy già qualificato per le misure di riferimento. La ricostruzione ha prodotto byte identici, e la rilettura ha rifiutato la modifica del limite di saturazione.

Questi parametri fissano l'estrazione di riferimento. Restano da qualificare l'operatore PixInsight, la corrispondenza dei suoi output per stella e il criterio quantitativo di accettazione. L'ammissione R4 riguarda l'eventuale avvio e rimane da richiedere.