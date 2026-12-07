# BKL-046 · Ripetibilita fotometrica di stelle reali di Orione ZTF

Due coppie di visite su quattro notti, rispettivamente 80 e 79 stelle appaiate. Le 79 stelle della seconda coppia compaiono anche nella prima; le due coppie sono repliche temporali. Il fit mantiene la posizione PS1, la stessa regione di 9x9 pixel e il medesimo fondo affine. I due profili sono la PSF empirica DAOPhot centrale e la gaussiana circolare integrata sui pixel.

| Coppia | Scarto mediano fra visite, empirica / gaussiana | Dispersione assoluta mediana dopo centratura, empirica / gaussiana |
| --- | ---: | ---: |
| 2018-09-04 / 2018-11-25 | +0,046 / +0,231 mag | 0,046 / 0,037 mag |
| 2018-12-28 / 2019-01-07 | -0,020 / -0,028 mag | 0,035 / 0,022 mag |

La gaussiana riduce la dispersione dopo aver sottratto uno scarto comune per coppia, ma mostra uno scarto di scala piu grande nella prima coppia. Prima della centratura la mediana dell'errore assoluto favorisce l'empirica nella prima coppia e la gaussiana nella seconda. La ripetibilita relativa lascia aperta l'accuratezza assoluta del flusso. Il rapporto conserva le magnitudini appaiate e i conteggi di rifiuto.

La regola da fondo con maschera nulla lasciava zero stelle. Per i timbri stellari sono ammessi i soli bit di rilevamento 1 e 11. Tutti gli altri bit restano esclusi e il controllo del livello di saturazione continua ad applicarsi. Fonte: [ZTF Science Data System, sezione 10.3](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_pipelines_deliverables.pdf#page=78).

Riprodurre con Python 3.12 e OPENBLAS_NUM_THREADS=1, passando a misura.py la cartella fonti dell'archivio BKL046-ZTF-Orion-Poisson-GLS-20261207. Due esecuzioni hanno prodotto lo stesso JSON. Nessuna prova PixInsight.