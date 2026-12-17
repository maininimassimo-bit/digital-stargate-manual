# BKL-046 · Verifica fuori campione del continuo DeMCELS

Si stima la differenza tra il prodotto N662 e quello con continuo sottratto sui punti comuni dei 44 casi già fissati. La banda r entra con un coefficiente e un offset, oppure con un coefficiente e un fondo piano. La stima usa tre quadranti dell'anello per volta. Il quadrante escluso misura l'errore spaziale e l'intera apertura rimane fuori dalla stima.

Il contrasto ricostruito è negativo in tutte le 704 combinazioni di tessera, caso, modello e quadrante. I casi riusano immagini e una sola posizione. Per il modello con r e offset, la mediana dell'errore assoluto del contrasto rispetto al prodotto pubblicato è circa 12 DN in T09 e 26 DN in T08. Con il fondo piano è circa 15 DN e 38 DN. Il fondo piano riduce il P90 dell'errore puntuale nei quadranti esclusi, ma non migliora la mediana dell'errore di contrasto in apertura.

Il risultato mostra che una stima locale basata su r riproduce il segno del prodotto pubblicato. Il riferimento del fit è la differenza fra due prodotti della stessa riduzione. Restano aperti la separazione fra continuo e contributi di riduzione, i modelli PSF e la trasferibilità a un'altra zona. Nessuna prova PixInsight.

Per riprodurre usare verifica.py con cartella di uscita, runtime con NumPy e Astropy, cartella dei pacchetti SciPy e radice dell'archivio coordinatore.
