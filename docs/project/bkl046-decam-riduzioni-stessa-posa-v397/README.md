# BKL-046. Riduzioni DECam della stessa posa v397

Ho acquisito dal NOIRLab i quattro estratti SCI LS9 per le stesse esposizioni g e gli stessi CCD. Ho verificato la corrispondenza con gli originali per EXPNUM, OBSID, ora, EXPTIME, filtro, tipo di prodotto, CCD e dimensioni. Il quarto estratto è arrivato al secondo tentativo. L'errore iniziale resta archiviato.

Solo l'esposizione 791385, CCD N31 in NGC 1291, ha punti zero confrontabili nelle due riduzioni, entrambe con PHOTREF Gaia. MAGZERO e MAGZPT differiscono di 0,008 mag fra V4.1 e V4.9. Gli altri tre header LS9 disponibili non contengono MAGZERO, MAGZPT o PHOTREF. Non è stato quindi possibile costruire con questi header una coppia Gaia/PS1 per la stessa posa.

Il risultato riguarda i metadati degli estratti. Un confronto di flussi richiede le maschere DQ corrispondenti e la verifica delle convenzioni. Repliche identiche. Nessun avvio PixInsight e nessuna chiusura scientifica.

[NSF NOIRLab Astro Data Archive](https://astroarchive.noirlab.edu/)