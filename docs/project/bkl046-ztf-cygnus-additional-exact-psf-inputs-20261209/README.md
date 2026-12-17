# Cigno | Recupero di altri prodotti PSF esatti

IRSA ha restituito il FITS centrale della visita del 14 agosto 2018. È una matrice finita di 23 × 23 pixel con somma unitaria. Il valore FWHM di 2,2553 pixel coincide con il log dello stesso campo, CCD, quadrante ed esposizione. Le visite con FITS centrale verificato salgono così a tre. [Prodotti ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)

Per il 1 luglio è stata recuperata anche la tabella DAOPHOT, con 6.627 coefficienti finiti. Per quella visita sono ora disponibili entrambi i prodotti originali e quindi il confronto necessario per verificare la conversione prima di applicarla alla visita del 15 luglio. Il FITS centrale del 15 luglio resta indisponibile. Il confronto congelato a quattro visite è ancora aperto.

`verifica.py` accetta il percorso di questo pacchetto, il percorso degli asset Cigno originali con i log di elaborazione, il percorso del runtime NumPy/Astropy e un nuovo file di uscita. Le impronte verificano i byte dei due prodotti acquisiti.
