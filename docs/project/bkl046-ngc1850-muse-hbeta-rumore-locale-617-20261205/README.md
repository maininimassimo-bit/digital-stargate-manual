# Dispersione locale nei cubi MUSE della sorgente 617

Due griglie di aperture senza picchi di continuo identificati, centrate attorno a 617, campionano le stesse visite del test di iniezione. In ciascuna finestra laterale una gaussiana di FWHM 3,2 Å, con livello e pendenza liberi, stima l'ampiezza apparente di una riga di prova. Il rapporto sotto è la dispersione robusta, misurata attraverso i rapporti ampiezza/sigma, rispetto alla previsione unitaria della varianza diagonale FITS STAT.

| Visita | Raggio (pixel) | Aperture | Rapporto nelle finestre laterali | Mediana apparente al centro Hβ (10⁻²⁰ erg s⁻¹ cm⁻²) |
|---|---:|---:|---:|---:|
| 2019 | 2 | 62 | 1,02–1,48 | −17.495 |
| 2019 | 3 | 28 | 0,91–1,67 | −40.363 |
| 2021 | 2 | 68 | 1,06–1,96 | −13.839 |
| 2021 | 3 | 36 | 1,19–2,00 | −30.357 |

La griglia esclude i 350 picchi più evidenti nel continuo e usa aperture geometricamente disgiunte all'interno di ciascuna configurazione. Il loro contenuto può ancora comprendere luce diffusa o stellare e le configurazioni si possono sovrapporre. L'ampiezza al centro delle aperture di controllo è un fit sulla somma di apertura, senza sottrazione annulare né rimozione di una fotosfera. La forte differenza tra continuo e centro Hβ non consente di usare le pseudorighe laterali come distribuzione nulla per un limite di flusso della sorgente. I risultati quantificano la dispersione osservata e non attribuiscono tutta la dispersione alla covarianza strumentale.

Il verificatore usa i FITS e i dati con pin della prova di iniezione. Due esecuzioni hanno prodotto lo stesso SHA-256 f6d3a8526cb0ae3bb404d5a99c94f2cf2d717ae0b7c444cb790369b3728c952f.

    python -B rumore.py RADICE_ARCHIVIO nuovo-riscontro.json

[Verifica di iniezione nel cubo e istruzioni di riproduzione](../bkl046-ngc1850-muse-hbeta-iniezione-cubi-617-20261205)
