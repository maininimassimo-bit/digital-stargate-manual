# Cigno | Controllo della conversione DAOPHOT sulla visita del 1 luglio

Per lo stesso campo, CCD, quadrante ed esposizione, confronto il FITS centrale di archivio con due modelli calcolati dalla tabella DAOPHOT. Il primo integra la base gaussiana nei pixel. Il secondo aggiunge la prima tabella di residui, campionata ai centri della griglia di 23 × 23 pixel. Entrambi sono normalizzati a somma uno. Nessun parametro è stato stimato sul FITS di riferimento. [Modello PSF DAOPHOT](https://iraf.readthedocs.io/en/latest/tasks/noao/digiphot/daophot/psf.html) · [Prodotti ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)

| Modello | Peso del pixel centrale | Distanza L1 dal FITS | RMSE per pixel |
| --- | ---: | ---: | ---: |
| FITS centrale IRSA | 0,12710 | 0 | 0 |
| Gaussiana integrata | 0,12426 | 0,32261 | 0,002034 |
| Gaussiana integrata e tabella centrale | 0,10397 | 0,16009 | 0,001401 |

La tabella migliora lo scarto complessivo rispetto alla sola gaussiana, ma la ricostruzione sottostima il peso centrale di circa il 18,2%. Il calcolo non riproduce il prodotto centrale d'archivio. La visita del 15 luglio resta esclusa dal confronto con i FITS centrali esatti.

Per riprodurre, usare `confronta.py` con il file DAOPHOT e il FITS centrale originali del 1 luglio, il runtime scientifico NumPy/Astropy e un nuovo output.
