# BKL-046 MARS DECam · fascicolo del launcher V3

Il fascicolo raccoglie i byte del candidato per il padre nativo, l'ingresso R4 su FD3, il firmatario, il broker Windows, il profilo Gaia e il piano differenziale. L'archivio contiene 53 file. Il manifest distingue i file inclusi dai 20 riferimenti installati e vincola l'albero numerico di Astropy e NumPy con un'impronta calcolata sui suoi 2.387 file. I cataloghi e i FITS restano nello storage fisico e sono verificati dai rispettivi vincoli durante la presa in carico.

Su DSG-Shared il verificatore ha riletto l'archivio e i riferimenti installati. Da una directory pulita sono stati importati 31 moduli Python ed è stata verificata la sintassi dei moduli Node. Il collaudo ha respinto l'alterazione del manifest e dell'archivio, l'operazione estranea e la ripetizione del tentativo. Per ripetere il collaudo, fornire a `collauda.py` lo SHA-256 del manifest pubblicato nel rapporto.

Il fascicolo fissa le sorgenti candidate per l'esame tecnico. Mancano ancora il collegamento effettivo del broker al firmatario nel servizio Windows, la qualifica con il token reale in sessione 0 e le revisioni ARB e RQ del launcher integrato. Il manifest non conferisce autorità di avvio o rilascio. Il collaudo non ha richiesto ammissione R4 né avviato PixInsight.
