# BKL-046 · Diagnosi del fit Hα MUSE nella zona comune di 30 Doradus

Il replay verifica i byte del cubo ESO e usa gli stessi sei blocchi di 5×5 spaxel. Riproduce gli stati del fit Hα originale e i valori misurati con tolleranza relativa di 0,01%. Nella zona MUSE [224,288] il fit originario esaurisce le valutazioni della funzione obiettivo.

Un secondo fit usa lo stesso profilo gaussiano con continuo lineare. Cerca centro e larghezza su una griglia e li rifinisce entro i limiti originari, stimando a parte i coefficienti lineari con i pesi STAT. Nella zona comune il risultato varia da 0,85 a 1,86 milioni nelle unità di flusso integrate del cubo cambiando finestra fra ±6, ±7 e ±8 Å. Le due finestre più strette portano la soluzione presso un limite. Il chi quadrato ridotto rimane fra 357 mila e 539 mila. Anche le cinque zone di controllo hanno residui molto maggiori di quanto atteso dai soli pesi STAT, con sensibilità del flusso inferiore all'1% tra le finestre utilizzabili.

L'esaurimento delle valutazioni spiega il codice di errore originario. Il nuovo fit mostra che cambiare ottimizzatore non basta a qualificare il flusso nella zona di interesse. Resta aperto il modello spettrale e di rumore, insieme al confronto tra immagini con PSF misurata. Nessuna prova PixInsight.

Per riprodurre usare verifica.py con cartella di uscita, runtime con NumPy e Astropy, cartella dei pacchetti SciPy e radice dell'archivio coordinatore.
