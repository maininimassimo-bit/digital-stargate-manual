# NGC 1850, profili H-beta MUSE di 617 e dei controlli HST

Le finestre laterali di continuo forniscono la registrazione Gaia senza usare H-beta per trovare il centro. Il fit esclude 617 e i nove controlli HST. La traslazione e validata con stelle tenute fuori dal fit.

| Prodotto | Abbinamenti di verifica, prima e dopo | Residuo mediano dopo | Controlli HST misurabili |
| --- | ---: | ---: | ---: |
| 15 gennaio 2019 | 8 -> 77 | 0,098 arcsec | 4/9 |
| 6 febbraio 2021 | 5 -> 86 | 0,107 arcsec | 6/9 |
| Combinato | 5 -> 79 | 0,089 arcsec | 6/9 |

Per 617 la larghezza equivalente osservata nella finestra 4848–4882 Angstrom e positiva nelle due visite disgiunte. Varia da 5,76 a 5,92 Angstrom nel 2019 e da 5,61 a 5,67 Angstrom nel 2021 nei quattro modelli di apertura e fondo. Valori positivi indicano un deficit di flusso rispetto al continuo interpolato. Il deficit e presente anche nei controlli misurabili. Quattro controlli sono misurabili in entrambe le visite. L'intervallo congiunto dei loro risultati si estende da circa 4,24 a 6,26 Angstrom. Il combinato si sovrappone alle epoche e resta un controllo di sensibilita. [Ingressi e intervalli MUSE](../bkl046-ngc1850-muse-hbeta-controlli-hst-20261205/README.md)

I profili sono misure di apertura. Non separano i contributi di 617, delle sorgenti vicine e dell'emissione diffusa. HST e MUSE sono a epoche diverse. Il calcolo non attribuisce il deficit all'assorbimento intrinseco di 617 o a un unico contributo, e non qualifica uno spettro indipendente o un flusso di emissione.

I due rapporti coincidono per SHA-256 d43b829331a2895fd759bcf5a00a3b919d785049a4c7b16a4ffc426edcf39f11. La registrazione riusa le misure di picco e l'associazione reciproca di registra.py v683 con il pin richiesto dal codice. Versioni di riproduzione NumPy 2.3.5, Astropy 7.2.0 e SciPy 1.16.3.

    python -B misura.py DIRECTORY_MISURA DIRECTORY_FITS_MUSE CATALOGO_GAIA_CSV REGISTRA_V683_PY nuovo-riscontro.json
