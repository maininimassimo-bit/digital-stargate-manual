# BKL-046 · Controlli luminosi SMP31 a PSF comune sul CCD N6

Il controllo usa la coppia DeMCELS 810113 (800 s) e 810107 (30 s), versione calibrata `vx`. La fotometria nativa è riprodotta per 38 sorgenti distinte. Una sorgente appartiene sia al campione luminoso sia al gruppo di verifica e compare solo nel primo. Le sei stelle di calibrazione restano separate. La dispersione gaussiana circolare comune è fissata usando la maggiore varianza stellare misurata, con un margine di 0,015 arcsec², per una FWHM di 1,183″.

Per ogni sorgente e apertura si usa l’intersezione delle maschere prima e dopo convoluzione, con copertura minima del 99,5%. Fondo locale e centratura sono misurati sulle pose originali. Per ogni raggio e versione della PSF la scala fotometrica viene ricalcolata sulle stesse sei stelle. Le righe senza margine sul rivelatore o con copertura insufficiente sono conservate nel rapporto.

| Campione | Apertura | Sorgenti comuni | Scarto mediano nativo | Scarto mediano a PSF comune |
| --- | ---: | ---: | ---: | ---: |
| Luminoso | 2,5″ | 23 | −4,08% | −3,79% |
| Con filtro Gaia | 2,5″ | 9 | −4,53% | −4,31% |
| Luminoso | 3,5″ | 21 | −5,92% | −5,96% |
| Con filtro Gaia | 3,5″ | 9 | −6,20% | −6,12% |

Dopo la convoluzione tutti i controlli luminosi utilizzabili hanno ancora scarto negativo in ciascuna apertura. Nel gruppo di verifica a 2,5″ la mediana è −0,51% e cinque scarti su otto sono negativi. Il modello prova la sensibilità a un adeguamento gaussiano della PSF. Restano aperti le differenze di forma oltre la covarianza, la stabilità delle sorgenti durante le pose, la calibrazione indipendente della risposta e il nucleo saturo. La replica del rapporto ha prodotto lo stesso SHA-256, `91e135e28c097836283a579788b4405fb3f76785a89e7938a2c4f7fbf034c753`.

Per replicare, usare gli ingressi indicati dal verificatore, Astropy 7.2.0, NumPy 2.3.5 e SciPy 1.16.3. L’avvio di riferimento usa un solo thread OpenBLAS. La ricevuta del wheel SciPy identifica il binario usato.
