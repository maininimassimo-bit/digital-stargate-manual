# BKL-046 · Ingressi IGAPS per il futuro confronto bilineare nativo

Il fascicolo riprende tutti i 266 riquadri valutati nei tre campi di verifica 0857, 0872 e 0842. Ricostruisce le due pose di ciascun riquadro dagli ingressi IGAPS fissati, applicando qualità di rivelatore, registrazione WCS e detrending del controllo originale. Verifica che le varianze e la covarianza a 1×1, 3×3 e 7×7 coincidano con le misure archiviate prima di introdurre gli spostamenti controllati.

Ogni coppia è codificata in due piani Float32 da 64×64 pixel, con lo stesso fattore di scala e lo stesso offset. Il manifesto conserva impronta, dimensioni, CCD e coordinate dei riquadri, scala di decodifica e varianze attese per cinque fasi. Il riferimento numerico usa la regione interna 62×62 e prevede 2.660 immagini e 3.990 confronti di varianza. Nel controllo aritmetico, arrotondare il riferimento a Float32 cambia la varianza di una frazione massima pari a 5,18e-7.

Il caso futuro isola l'effetto di traslazioni subpixel controllate su pose già riallineate in WCS. Il risultato riguarda questa primitiva e queste fasi. La registrazione WCS nativa, il comparatore sui risultati, il launcher revisionato e l'ammissione restano requisiti distinti. Il testimone Stream34 v11 usa il proprio piano di I/O con otto file. L'asse NOISE_FLUX/3 resta aperto.
