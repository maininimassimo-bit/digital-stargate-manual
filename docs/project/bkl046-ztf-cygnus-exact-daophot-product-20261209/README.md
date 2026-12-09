# Cigno | Tabella PSF DAOPHOT del 15 luglio 2018

Per l'esposizione `20180715425949`, campo 768, filtro ZTF r, CCD 02, quadrante 4, IRSA ha restituito il prodotto originale `sciimgdao.psf`. Due scaricamenti indipendenti hanno restituito gli stessi 88.465 byte. Il parser verifica l'intestazione gaussiana, due parametri analitici positivi e 6.627 coefficienti finiti, pari a tre tabelle da 47 × 47. [Prodotti ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html) · [Pipeline ZTF](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_pipelines_deliverables.pdf)

Il prodotto recuperato è il modello con tabella di correzione spaziale. Il nucleo FITS centrale di quella visita manca ancora. Prima di usare un nucleo ricostruito nei confronti fotometrici occorre verificare la conversione su esposizioni con entrambi i prodotti originali. La validazione a quattro visite resta aperta.

Il file si verifica localmente con Python `-I -S -B acquisisci.py` passando la directory del pacchetto e un nuovo rapporto. L'opzione `--acquire` serve a ripetere i due scaricamenti in una directory priva del prodotto.
