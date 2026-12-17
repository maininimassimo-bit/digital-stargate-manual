# BKL-046 · Risoluzione della WCS delle pose brevi NGC288

La diagnostica sulle posizioni WCS iniziali delle pose brevi mostra che il segnale previsto dalla posa lunga e ampiamente superiore alla soglia SNR 15. Il segnale misurato a quelle coordinate e invece quasi nullo nella mediana. Solo 35 dei 2543 nuclei controllati portavano il bit DQ 4096 nei FLT MAST; nei FLT ricalibrati il bit e assente. I confronti dei valori SCI ed ERR hanno confermato la corrispondenza dei pixel.

Il controllo completo dei quattro chip ha poi verificato l'identita di SCI ed ERR fra FLT ricalibrato e FLT d'archivio. I riferimenti WCS danno posizioni differenti, con distanza mediana fra 44,11 e 55,75 pixel. Usando in memoria la WCS d'archivio e le matrici del FLT ricalibrato, tutti i chip superano i criteri preesistenti di astrometria. Il P90 dei residui sui tasselli riservati varia fra 0,363 e 0,410 px, contro il limite di 0,75 px. Sono state associate da 317 a 337 ancore nei tasselli riservati per chip. La prova non cambia i FITS e non usa gli otto bersagli scientifici per il fit.

L'esito qualifica questa combinazione di WCS e pixel per il controllo astrometrico dei quattro chip. La ricomposizione e la verifica fotometrica sui nuclei saturi restano da ripetere usando la trasformazione ora disponibile. Nessun avvio PixInsight.

Riprodurre da DSG-Shared eseguendo diagnosi.py e wcs-archivio.py con la radice dei pacchetti ACS e OPENBLAS_NUM_THREADS=1. I due riscontri sono riproducibili byte per byte.