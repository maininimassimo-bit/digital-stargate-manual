# BKL-046 · MARS · Ripetibilità relativa delle pose DECam

Sulla griglia TAN fissata sono stati confrontati Orion e M20 fra le due nuove pose di ciascun campo. Si mantengono le sole posizioni con quattro pixel SCI finiti e DQ=0 in entrambe le immagini. Il campionamento è bilineare. Le differenze sono seconda posa meno prima. La seconda posa viene anche riscalata al MAGZERO della prima usando i metadati della Community Pipeline. Non si aggiunge una correzione di fondo alla differenza.

| Campo | Punti comuni | Differenza mediana iniziale | Differenza mediana a MAGZERO comune | Errore di forma centrato iniziale / riscalato |
| --- | ---: | ---: | ---: | ---: |
| Orion | 40.436 | +38,85 | +10,82 | 9,66% / 9,33% |
| M20 | 42.751 | −54,34 | −57,79 | 7,37% / 7,37% |

Le differenze sono espresse nella scala strumentale della prima posa dopo riscalatura. In Orion la dispersione robusta della differenza sale da 82,02 a 90,92. Con zeropoint comune, le mediane dei riquadri con supporto sufficiente vanno da −439,36 a +288,26 per Orion e da −128,78 a −20,68 per M20. I riquadri insufficienti restano nel rapporto.

La riscalatura del solo zeropoint lascia differenze di livello e di forma. Il campione comprende luce diffusa, stelle e rumore. Il risultato è diagnostico per due coppie quasi consecutive, senza omogeneizzazione della PSF o controllo indipendente del fondo già sottratto dalla pipeline. Non qualifica la risposta assoluta del segnale diffuso e non misura l'effetto di MGC. Nessun avvio PixInsight.

Dati dell'Astro Data Archive di NSF NOIRLab. [Definizione di MAGZERO e MAGZPT della Community Pipeline](https://datalab.noirlab.edu/help/index.php?qa=1767&qa_1=decam-photometry-for-skysub-image-products).

Il ricalcolo ha riprodotto il rapporto byte per byte.

SHA-256 archivio H e79edeb1cbca60e9bc2fd83747ba0575dca1de7092e17332cbe7ee6cd920dde9.
SHA-256 riscontro bfa5bcbc4c55bee40b6e81b0a805f0beb54f6a1fd5fe543cc62fa0b8bd5a3a36.
