# Confronto sintetico F606W Gaia DR3 e Hubble A8

Interrogare Gaia DR3 Synthetic Photometry GSPC sui tre identificativi geometrici v481, conservando flusso F606W, errore, magnitudine e flag. Per ogni sorgente verificare il riferimento HST A8 e usare PHOTFLAM dall'estensione SCI del chip. Convertire il flusso da W m⁻² nm⁻¹ in erg cm⁻² s⁻¹ Å⁻¹ moltiplicando per 100 e ricavare il conteggio atteso dividendo per PHOTFLAM. Non confrontare magnitudini di sistemi differenti.

Applicare solo alle aperture A8 già misurate le frazioni tabulate ACS ISR 2020-08 per F606W. Per raggi 5, 7 e 9 pixel le frazioni sono rispettivamente 0,865, 0,895 e 0,910. Riportare anche il flusso senza correzione, l'errore condizionale A8, l'errore di catalogo e il flag Gaia. Mantenere separati i limiti dovuti ai fattori di apertura, alla contaminazione, all'eventuale variabilità tra epoche e alla calibrazione temporale.

Il controllo confronta la fotometria A8 insatura con un riferimento fotometrico esterno nello stesso filtro. Da solo non valida la linearità nella posa lunga.
