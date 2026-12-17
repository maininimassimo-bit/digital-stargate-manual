# BKL-046 — Trasferimento UVIS F814W su due campi esterni

Il protocollo NOISE_FLUX/3 usa le prime due pose F814W di SN 2004et (436 s) e SN 2009ib (455 s). Le quattro immagini FLC sono rilette dai file verificati con SHA-256 e mantengono le proprie maschere DQ d'archivio. Il campionatore ereditato propaga la covarianza del ricampionamento WCS nelle aperture compensate da 3, 5 e 9 pixel. Si escludono le vicinanze delle sorgenti presenti nei cataloghi Gaia fissati, limitati alla selezione astrometrica precedente. Le sorgenti escluse dal catalogo e i residui di registrazione possono ancora contribuire.

Per ogni coppia si separano blocchi di stima, calibrazione e verifica. Il modello esterno riceve gradiente e varianza dell'apertura ma non il residuo del campo bersaglio. Gli intervalli nominali al 95% sono confrontati sui medesimi riquadri di verifica. La tabella riporta il modello condizionato al gradiente calibrato sull'altro campo di supernova.

| Campo bersaglio | Raggio | ERR con covarianza, ±1,96σ | Coperti dal modello esterno | Copertura minima di un blocco |
| --- | ---: | ---: | ---: | ---: |
| SN 2004et | 3 px | 94,9% | 311/313 | 90,9% |
| SN 2004et | 5 px | 94,8% | 330/348 | 66,7% |
| SN 2004et | 9 px | 91,3% | 334/343 | 81,8% |
| SN 2009ib | 3 px | 92,2% | 295/309 | 60,0% |
| SN 2009ib | 5 px | 91,0% | 322/332 | 80,0% |
| SN 2009ib | 9 px | 94,2% | 347/359 | 81,8% |

Il modello dell'altro campo raggiunge almeno il 95% in cinque condizioni aggregate su sei. L'intervallo calibrato su Omega Centauri copre tutti i casi nei due campi, con una semiampiezza mediana fra 2,1 e 5,6 volte quella del modello dell'altra supernova. La copertura aggregata non attesta la copertura di ogni blocco. Le misure usano le stesse pose a tutti i raggi. Le terze esposizioni sono conservate per una verifica prospettica e non entrano in questa misura.

Due ricalcoli su DSG-Shared hanno riscritto lo stesso rapporto. misura.py riceve una nuova directory di output con il protocollo e la radice del materiale su O. Il rapporto conserva i conteggi DQ, le impronte degli ingressi, gli esiti per apertura e le metriche. NOISE_FLUX/3 resta aperto. Zero esecuzioni native e zero chiusure scientifiche. [Controllo precedente sui domini privi di supporto comune](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/a7e120278e812b39f2f64eace2fe28b61a603604)

Rapporto SHA-256 `c6630860c9902f7a02ef01763a9d83156add495fcfd800068ba5edef13a23908`. Fascicolo `BKL046-UVIS-covarianza-F814W-campi-esterni-v1-documentazione-v2.zip` verificato su H fisico. SHA-256 `012aad042f150d07d128fffa4c8d2fbf84657945bca30cf5a98e61b0266496e9`.
