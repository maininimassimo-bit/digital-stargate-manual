# BKL-046 · ZTF, separazione del fondo e del guadagno su pixel appaiati

Il controllo usa le pose ZTF archiviate Orion e M20 e le maschere originali. Riprende le 255 e 311 sorgenti fissate nel precedente oracolo. In ogni riquadro di 25 × 25 pixel confronta la fotometria ad anello con una stima per differenza. La differenza fra l'immagine trattata e quella di riferimento è descritta da un termine proporzionale ai pixel di riferimento più un fondo polinomiale locale. Il protocollo fissa gradi 0, 2 e 4, fondi sinusoidali da 64 DN lungo i due assi e guadagni iniettati pari a zero e +2%.

Per un periodo di 64 pixel, il peggior 95º percentile dell'errore assoluto nella stima del guadagno è 3,76 punti percentuali in Orion e 14,31 in M20 usando l'anello. Con il fondo appaiato di grado 2 scende rispettivamente a 0,0435 e 0,1580 punti. Con grado 4 arriva a 0,0009 e 0,0029 punti sulle iniezioni provate.

Il controllo di traslazione usa interpolazione lineare lungo x per simulare uno spostamento di 0,1 pixel, con guadagno effettivo zero. Il grado 4 produce errori al 95º percentile di 1,94 punti in Orion e 2,36 in M20. Anche il grado 2 è sensibile alla traslazione. Prima dell'impiego nativo occorre quindi verificare la registrazione effettiva dei pixel oltre all'uguaglianza del WCS dichiarato. Il confronto ad anello rimane una misura complementare.

L'esito riguarda le perturbazioni note iniettate su due pose. Non attesta l'efficacia di MARS, la validità assoluta del modello di fondo o una soglia di accettazione. La replica ha prodotto lo stesso SHA-256. Nessuna esecuzione nativa. [Controllo della griglia di fondo](../mars-ztf-oracolo-fasi-lattice-20261203/README.md)

Riproduzione con verifica.py, dipendenze Python, directory dei FITS, acquisizione.json, riscontro.json dell'oracolo a scala fissa, misura.py originale, protocollo.json e un nuovo output.
