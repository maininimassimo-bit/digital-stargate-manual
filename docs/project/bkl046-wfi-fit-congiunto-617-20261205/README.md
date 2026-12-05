# NGC 1850, fit congiunto WFI della sorgente 617

Quattro pose ERE/50 del 25 e 26 settembre 2002. Il piano fissa le coordinate sulle registrazioni esistenti, i tre vicini confermati da HST, due gradi del fondo e nove combinazioni di larghezza trasversale e scarto lungo la dispersione. Il fit mantiene libere le ampiezze con segno e consente a ciascun vicino di variare fra le pose. Il modello comune impone la stessa ampiezza in ADU alla sola 617. La dispersione robusta nel bordo di ciascuna posa determina il peso, senza una covarianza per il fondo nebulare.

- Il fit comune ? negativo in 18 prove su 18, con ampiezze da circa -8759 a -423 ADU. Tutti i 72 fit che omettono una posa sono negativi.
- La posa LMC 4B ? l'unica a dare fit positivi dopo l'inclusione dei vicini, in 12 prove su 18. Le altre tre pose danno ampiezze negative in tutte le combinazioni. Il segno in LMC 4B cambia fra modelli.
- L'inclusione dei tre vicini aumenta la varianza geometrica formale dell'ampiezza di 617 di un fattore da 1,32 a 6,59 nei modelli a rumore uniforme.

Il risultato riguarda i modelli provati con le geometrie disponibili. L'ampiezza con segno non misura un flusso fisico. Il confronto non consente stime di significativita calibrate, un limite superiore fisico, l'identificazione della riga o la qualifica di uno spettro indipendente.

I quattro FITS e i tre rapporti di ingresso sono verificati per SHA-256 prima del fit. Due passaggi con NumPy 2.3.5 e Astropy 7.2.0 producono lo stesso SHA-256 del rapporto, 84f1d94498dcbad1400988a53de077d27ea05062bd631325991812712ada0726.

Riproduzione con le quattro immagini FITS ESO espanse e i tre JSON individuati dal piano. Il nome di ogni file FITS deriva dal suo identificativo ESO sostituendo i due punti con trattini.

    python fit.py DIRECTORY_WFI RAPPORTO_AFFOLLAMENTO piano.json nuovo-riscontro.json
