# BKL-046 · Effetto fotometrico dell'azzeramento dei campioni Gaia XP negativi

Per le 33 sorgenti storiche con campioni negativi si confronta il flusso sintetico con valori conservati e con valori negativi portati a zero prima dell'interpolazione. Restano fissi i pesi di risposta, la griglia XP e le sorgenti. La quadratura di Simpson è applicata tra nodi combinati delle due griglie lineari. Il prodotto con il peso fotonico è un polinomio di grado al più tre su ogni intervallo. La curva EOS è una risposta per irradianza, già misurata come tale, quindi non riceve un secondo fattore λ.

| Passband | Mediana e massimo dello spostamento assoluto (mmag) | Frazione del peso di risposta nella griglia XP |
| --- | ---: | ---: |
| Gaia BP | 0,079 · 1,243 | 99,87% |
| Gaia RP | 0 · 0 | 99,71% |
| WFC3 UVIS1 F390M | 9,22 · 354,14 | oltre 99,999% |
| WFC3 UVIS1 F390W | 3,78 · 48,28 | 98,96% |
| WFC3 UVIS1 F438W | 0,003 · 0,100 | oltre 99,999% |
| EOS 6D B, curva di laboratorio 380–720 nm | 0,002 · 0,076 | 100% della curva misurata |

La differenza raggiunge 10 mmag per 16 sorgenti su 33 con F390M e per 10 su 33 con F390W. I risultati F336W sono limitati all'intersezione con la griglia XP, pari al 50,91% del peso della risposta. La frazione misura la copertura della curva e non la frazione di flusso della sorgente. Nessuna estrapolazione spettrale fuori griglia.

Il confronto è fotometria sintetica su sorgenti selezionate per il segno e non stima l'incidenza nel campione completo. Il controllo mostra il bias introdotto dall'azzeramento per questi prodotti e filtri. La calibrazione assoluta e il confronto con immagini indipendenti restano aperti.

Riproduzione con Python 3.12 e NumPy. Eseguire calcola.py DIRECTORY_CURVE DIRECTORY_CASI_NEGATIVI DIRECTORY_PACCHETTI. Gli ZIP ufficiali, la curva EOS e i dati Gaia sono archiviati per impronta su H:.

Fonti [passband Gaia (E)DR3](https://www.cosmos.esa.int/web/gaia/edr3-passbands) · [curve di sistema WFC3](https://www.stsci.edu/hst/instrumentation/wfc3/performance/throughputs) · [misura EOS 6D](https://github.com/ilia3101/SpectralMeasurements/tree/b61a2870588244c4a99bb0b74f392d1837d0adf5) · [Gaia XP tramite VizieR](https://vizier.cfa.harvard.edu/cgi-bin/VizieR-3?-source=I%2F355%2Fxpsample). Dati Gaia ESA, elaborati da DPAC.
