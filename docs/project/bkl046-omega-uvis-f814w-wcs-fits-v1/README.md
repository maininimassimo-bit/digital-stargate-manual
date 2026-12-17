# BKL-046 · Copie UVIS con WCS Gaia FPR in Omega Centauri

Per ciascuna delle due pose lunghe, sono state create copie FITS con il nome WCS BKL046-FPR-AFFINE-01. L'adattamento agisce sui due valori CRVAL e sui quattro coefficienti CD delle estensioni SCI. Le distorsioni originali restano disponibili. I blocchi dati di tutte le HDU sono stati riletti per byte, con SHA-256 identico all'originale. Anche gli hash dei due file di archivio sono rimasti invariati.

Fra la trasformazione FPR numerica e quella riletta dai FITS, lo scarto massimo su 4.032 nodi tenuti fuori dal fit di serializzazione è **0,00555 pixel**. Sulle stesse 866 coppie di stelle di controllo il P90 relativo dei FITS registrati è 0,554 pixel sul chip 1 e 0,268 sul chip 2. STWCS 1.7.7 ha riletto il nome, le distorsioni e le coordinate di tutte le estensioni SCI sulle copie. I pacchetti usati sono quelli vincolati al runtime del replay.

La verifica riguarda i file registrati e l'astrometria. Resta da usare il prodotto nel guest Linux e verificare che AstroDrizzle usi la WCS corretta in entrambi i rami. Nessuna esecuzione PixInsight e nessuna chiusura scientifica. [Documentazione sul WCS di input DrizzlePac](https://drizzlepac.readthedocs.io/en/latest/user_reprocessing/updatehdr.html)

