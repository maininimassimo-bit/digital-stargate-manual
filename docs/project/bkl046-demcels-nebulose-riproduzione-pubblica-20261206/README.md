# Riproduzione pubblica dei confronti STIS–DeMCELS

Il verificatore scarica in una cartella temporanea vuota il codice, i manifest e i rapporti dal commit pubblico fissato. Controlla ogni blob Git e ogni impronta SHA-256. Recupera da MAST, NOIRLab e CRDS i FITS e da GitHub le due curve N662 di KRED. Poi ripete le nove verifiche e confronta l'intero JSON prodotto con quello pubblicato. Per i compositi WFPC2 legge di nuovo da MAST soltanto gli header primari completi. Nessun input scientifico è copiato dall'archivio della VM.

La riproduzione parte dai manifest pubblici congelati. I risultati dinamici delle ricerche astronomiche che hanno portato alla selezione dei prodotti non fanno parte del replay. La prova verifica il recupero dei byte e i calcoli nello specifico perimetro pubblicato, senza stabilire una PSF assoluta o la chiusura scientifica dell'asse.

Servono Python 3.12, Astropy 7.2.0, NumPy 2.3.5 e GitHub CLI. Usare un percorso di output nuovo su un volume con spazio per i file temporanei.

    python -B riproduci.py GH_EXE nuovo-riscontro.json
