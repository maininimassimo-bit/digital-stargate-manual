# BKL-046 Orion ZTF · Trasferimento della scelta di convoluzione tra coppie di notti

La scelta della ricetta minimizza il P90 su una coppia di notti e viene valutata sull'altra, poi si invertono i ruoli. I due gruppi spaziali usano le stesse 57 e 47 stelle Gaia su tutte le notti. Il replay ricostruisce le misure archiviate, confronta convoluzione assente, nominale e stimata dai momenti e ripete la scelta omettendo ciascun settore. Le omissioni condividono osservazioni.

La ricetta scelta usando i momenti PSF è la stessa per entrambe le coppie e i due gruppi. La scelta ottimizzata per il rapporto tra aperture cambia tra le coppie per il gruppo da 47 stelle. Per raggio 7 la ricetta migliore cambia tra le coppie anche nel gruppo da 57 stelle. Rispetto alle immagini senza convoluzione, nella prima coppia rispettivamente 51 e 41 stelle migliorano nel rapporto fra le aperture pur peggiorando in almeno uno dei due errori di flusso. Il rapporto fra aperture da solo non basta per scegliere la ricetta fotometrica.

Gli errori di flusso usano scale separate per coppia e per raggio, stimate sulle stelle di addestramento. L'analisi non stabilisce la conservazione del flusso assoluto, la generalizzazione a nuovi campi o il comportamento nativo in PixInsight.
