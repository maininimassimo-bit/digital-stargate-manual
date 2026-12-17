# BKL-046 — Riconciliazione formale e Monte Carlo degli errori Gaia XP

La proiezione indipendente dei coefficienti DR3 ha riprodotto i flussi e le
covarianze formali GaiaXPy già archiviati, con scarti relativi L2 massimi
1,47e-16 e 5,36e-16. Il passaggio alla griglia personalizzata di 41 campioni
cambia poco gli scarti rispetto al prodotto campionato. Confrontando i
vettori degli errori in IC 1805, le mediane dello scarto relativo sono
23,37% senza troncamento, 32,77% con troncamento e fattore inferiore, 23,95%
con troncamento e prodotto del fattore superiore. In M8–M20 sono
21,18%, 61,60% e 57,06%.

La pagina GAVO descrive dieci estrazioni, mentre lo script collegato ne
imposta venti. Lo script usa la Cholesky superiore predefinita di SciPy
nel prodotto diretto con il vettore casuale. Se la fattorizzazione è
C = UᵀU, tale prodotto ha covarianza UUᵀ. Il confronto include entrambe
le convenzioni e non attribuisce a quella copia dello script la generazione
effettiva dei dati archiviati.

Nel modello simulato con troncamento e prodotto superiore, usando venti
estrazioni, lo scarto degli errori archiviati eccede il 95º percentile
simulato in 16/22 sorgenti di IC 1805 e 38/39 di M8–M20. Questo è un
controllo condizionato al modello, senza inferenza di significatività.
Le varianti provate non ricostruiscono il prodotto campionato. Manteniamo
distinti i due riferimenti, senza sostituire le marginali o chiudere
FILTER_COLOR/4. Due esecuzioni hanno prodotto lo stesso rapporto.

Fonte sul campionamento: https://dc.g-vo.org/gaia/s3/web/info
Sorgente collegato: https://dc.g-vo.org/gaia/s3/preview/static/dr3_to_mcsampled.py
