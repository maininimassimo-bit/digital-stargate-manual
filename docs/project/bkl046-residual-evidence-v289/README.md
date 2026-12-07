# BKL-046 · Rendiconto v289 e addendum di conoscenza

Il rendiconto collega sette rapporti sulla geometria di dither, sul CFA e sulla fotometria al registro v288. Tutti gli input sono stati riletti dai commit riportati in fonti.json e confrontati con le copie locali. L'addendum mantiene il riferimento al file di conoscenza precedente.

- Quattro pose con WCS osservato in WFC3 e ZTF. La soglia nominale di condizionamento passa in 40/78, 47/86 e 35/83 posizioni. Con tutte le perturbazioni campionate a ±0,05 pixel passano 13, 13 e 0 posizioni. Le perturbazioni campionate non certificano un limite continuo.
- Copertura Bayer, risposta fotometrica e propagazione della covarianza su geometrie osservate e mosaici sintetici. Il modello MSE dipende da segnale, rumore, apertura e ricostruzione. L'intervallo simulato non fissa una soglia di esercizio del sensore.
- Due sequenze RGGB reali con geometrie e calibrazioni congelate. Il debayer anticipato migliora la ripetibilità del blu in entrambe, mentre il verso dell'effetto nel rosso cambia. La risposta ai profili iniettati è condizionata alle maschere fisse. La calibrazione IC 1805 rimane provvisoria e senza dark-flat corrispondente.

Restano aperti 25 assi in sette famiglie e 19 criteri Owner. Le evidenze integrano quattro assi CFA, due assi sul rumore e tre criteri di consegna. Zero chiusure scientifiche. Validazione PixInsight, file di conoscenza finale e trasferimento GitHub completo ancora da verificare.

Per riprodurre, salvare i byte di ogni oggetto GitHub indicato in fonti.json sotto il relativo nome leaf nella cartella fonti e avviare Python 3.12 con `consolida-v289.py fonti.json fonti NUOVA_CARTELLA`. Due esecuzioni hanno prodotto gli stessi byte. Il pacchetto di archivio include le fonti congelate.
