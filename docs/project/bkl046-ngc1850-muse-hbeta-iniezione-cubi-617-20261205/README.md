# Iniezione di una riga Hβ nei cubi MUSE della sorgente 617

Due visite disgiunte del 2019 e 2021. Il verificatore rilegge i FITS e inietta una sorgente nelle copie in memoria di DATA. Usa le due larghezze spaziali estreme misurate nel continuo in ciascuna visita e una gaussiana spettrale FWHM 3,2 Å. Ripete le quattro estrazioni con sottrazione del fondo e l'adattamento del residuo stretto. L'iniezione zero riproduce esattamente i 144 adattamenti originali associati alle aperture. I registri includono anche i modelli centrati o allargati in modo diverso dalla riga iniettata.

| Flusso integrato iniettato (erg s⁻¹ cm⁻²) | 2019, positivi su 16 | 2021, positivi su 16 |
|---:|---:|---:|
| 0 | 0 | 0 |
| 1,0 × 10⁻¹⁶ | 0 | 0 |
| 3,0 × 10⁻¹⁶ | 11 | 16 |
| 4,5 × 10⁻¹⁶ | 16 | 16 |
| 6,0 × 10⁻¹⁶ | 16 | 16 |

La tabella usa il centro e la larghezza della riga iniettata. Le unità derivano da BUNIT nei FITS. La normalizzazione spaziale è su una griglia di 121 × 121 pixel, con oltre il 98% del modello incluso nel riquadro di iniezione. Le configurazioni riusano lo stesso rumore e i dati STAT restano fissi. Queste prove caratterizzano la risposta dell'estrazione in presenza del fondo e delle sorgenti reali. Un limite fisico di emissione con livello di confidenza richiede ancora una stima delle covarianze e la separazione del contributo stellare da quello diffuso.

Due esecuzioni hanno prodotto lo stesso SHA-256 97a641222d1d4e18208ea20055cd206092617aee0e6d6ea99776e61805db7106. Il codice usa i file delle verifiche precedenti con i nomi delle relative cartelle di archivio e controlla tutte le impronte prima dell'estrazione. Servono Python 3.12, Astropy 7.2.0, NumPy 2.3.5 e SciPy 1.16.3.

    python -B inietta-cubi.py RADICE_ARCHIVIO nuovo-riscontro.json

- [Ingressi MUSE ESO](../bkl046-ngc1850-muse-hbeta-controlli-hst-20261205)
- [Misura e registrazione originali](../bkl046-ngc1850-muse-hbeta-profili-617-20261205)
- [Modelli spaziali a partire dalla risoluzione HST](../bkl046-ngc1850-muse-hbeta-separazione-hst-20261205)
- [Adattamento del residuo stretto](../bkl046-ngc1850-muse-hbeta-residuo-stretto-20261205)
