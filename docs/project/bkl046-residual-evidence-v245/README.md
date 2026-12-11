# BKL-046 — Traslazione astrometrica nella visita F300X

Il test diagnostico riusa i tre riferimenti individuati dall'analisi esplorativa della stessa visita. Stima una traslazione con due stelle e confronta la previsione sulla stella omessa nel gruppo di pose trattenute. Il calcolo viene ripetuto scambiando i due gruppi. Cinque dei sei scarti sono entro 1 pixel. Il massimo è 1,031 pixel nel verso inverso. Il campione è piccolo e gli scarti derivano da centri stimati su griglia da mezzo pixel.

Dalle tre stelle del gruppo di stima si ottiene una traslazione di −0,0014 secondi d'arco verso est e +0,1745 verso nord. La previsione viene applicata alla posizione Gaia di P330E nelle due pose tenute da parte. Il controllo di simmetria delle ali richiede almeno 25 coppie di campioni validi e comuni a tutte le posizioni provate. Le quattro combinazioni di posa e anello ne conservano da 1 a 8. L'analisi non ha quindi un centro indipendente di P330E con cui validare la previsione.

L'asse PSF_PIXEL/2 resta aperto. Servono un riferimento osservabile o un modello delle ali verificato con maschera DQ e valutazione indipendente. Zero prove PixInsight e zero chiusure scientifiche. [Allineamento Hubble](https://hst-docs.stsci.edu/drizzpac/chapter-6-reprocessing-with-the-drizzlepac-package/6-2-image-alignment)
