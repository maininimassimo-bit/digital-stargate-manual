# BKL-046 · 30 Dor, sensibilità del profilo H-alfa alla PSF locale

Sono stati rigiocati i 25 punti celesti fissati sulla griglia A826. Il calcolo riproduce i profili originali dei cubi A818 e A785 con gli stessi campioni spettrali, le stesse finestre di continuo e varianze positive. Dai tre confronti stellari entro 13″, con entrambe le origini pixel, si ottengono sei kernel gaussiani per allargare A785 verso A818. Le larghezze dei kernel sono 0,284–0,351″ FWHM. Ogni canale viene trattato sulla sua griglia nativa e il supporto della convoluzione è almeno 99,5% per ogni punto utilizzato. [Misure del continuo vicino a H-alfa](../bkl046-30dor-muse-psf-trasferimento-spettrale-20261204/README.md)

Dopo l'allargamento, l'integrale del nucleo di A785 aumenta dello 0,08–0,10%. L'integrale delle ali cambia da −0,01% a +0,04%. Al canale 6568,74 Å il conteggio sotto il continuo resta **0 su 25** in tutti e sei gli scenari, come nelle due pose originali più brevi. Il prodotto storico A826 aveva 25 su 25 sullo stesso campione. [Controllo sulle esposizioni più brevi](../../bkl046-evidenze-native/30dor-muse-ritagli-replica-20261203/README.md)

La prova riguarda l'effetto sul campione di 25 punti del disallineamento di larghezza misurato nel continuo fra A818 e A785. La causa della depressione di A826 e la PSF dell'emissione di riga restano aperte. La misura lascia fuori DeMCELS e il campo C.

Due esecuzioni hanno prodotto lo stesso rapporto su H. Il verificatore accetta nell'ordine un nuovo percorso JSON di uscita, la radice dell'archivio coordinatore e i percorsi dei pacchetti Astropy/NumPy e SciPy. Zero avvii di PixInsight e zero chiusure scientifiche.
