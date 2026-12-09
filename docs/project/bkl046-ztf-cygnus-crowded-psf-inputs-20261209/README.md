# BKL-046 | Coppie PS1 nel Cigno e copertura delle PSF ZTF

Il catalogo pubblico PS1 DR2 ha 48.870 righe, pari al conteggio del servizio per gli stessi filtri. Applicando il protocollo M20 si ottengono 31 coppie. Ventuno superano i controlli di geometria, maschera, valori finiti e saturazione in tutte le quattro immagini ZTF del CCD02 Q4.

| Separazione | Candidate | Supporto verificato in quattro visite |
| --- | ---: | ---: |
| 2–3″ | 6 | 6 |
| 3–4,5″ | 17 | 10 |
| 4,5–6″ | 8 | 5 |

Sono disponibili due PSF centrali d'archivio. I rispettivi log sono verificati dopo il recupero del log della visita del 1 luglio. Le richieste IRSA per le PSF delle visite del 15 luglio e del 14 agosto hanno restituito HTTP 503 anche con richiesta non compressa e Range. Queste due visite hanno i log ma non le PSF richieste. Sulle due visite complete, tutte le 21 coppie hanno un fit nominale valido. Il supporto geometrico supera i minimi congelati, ma la copertura incompleta delle PSF esclude il confronto finale delle larghezze e della calibrazione tra quattro visite.

Per riprodurre le misure, usare Python -I -S -B, OPENBLAS_NUM_THREADS=1, e passare a misura.py la directory Filamenti-Campo-Indipendente, M20-Coppie-PS1-Osservate, il runtime scientifico NumPy/Astropy e un nuovo output. Per riprodurre il fit dopo il recupero aggiungere il percorso di recupero.json. Nell'archivio sono inclusi il CSV, i file ausiliari acquisiti e le prove delle richieste. [Archivio ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html) · [Cataloghi Pan-STARRS](https://catalogs.mast.stsci.edu/docs/panstarrs.html)
