# Riproduzione dei rapporti GaiaXPy da input pubblici

La prova usa il [protocollo congelato](../bkl046-gaiaxpy-covarianza-rapporti-banda-20261205/protocollo.json), la [matrice GaiaXPy](../../evidenze/bkl046-v571-matrici-gaia-dr3-20261205/Matrici-GaiaXPy-campionamento-reale-v1.npz) e il [riscontro storico delle bande](../bkl046-conoscenza-spcc-gaia-prove-v657/originali/0683-Studio-GaiaXPy-campionamento-reale-v1.json).

Con Python 3.12 e NumPy 2.3.5, passa allo script il protocollo, la matrice, il riscontro storico e il nome di un nuovo file di uscita, in quest’ordine. Il file prodotto in DSG-Shared coincide byte per byte con il [riscontro pubblicato](../bkl046-gaiaxpy-covarianza-rapporti-banda-20261205/riscontro.json). Il [riscontro di riproduzione](riproduzione.json) conserva le impronte dei file.

Le misure sono condizionate alla covarianza formale di una singola sorgente Gaia XP e a bande rettangolari teoriche.