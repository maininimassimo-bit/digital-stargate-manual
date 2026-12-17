# BKL-046 · Calibrazione stellare relativa delle 18 visite M20 ZTF

Il confronto usa 110 stelle comuni a tutte le visite e una visita di riferimento fissata, 20180619292442. Si misurano magnitudini a 3″ e 5″ con fondo locale e zero point MAGZP. Si confrontano i soli zero point FITS, una correzione mediana scalare per visita e un piano rispetto alla posizione sul rivelatore di riferimento. Le due correzioni sono stimate sugli altri tre quadranti e valutate sulle stelle del quadrante escluso.

A 5″, la mediana fra visite dell'errore assoluto mediano passa da 0,0206 a 0,0149 mag con la correzione scalare, che migliora 16 confronti su 17. Il piano migliora rispetto allo scalare in due confronti su 17. A 3″, la mediana passa da 0,0344 a 0,0112 mag con lo scalare, che migliora tutti i 17 confronti. Il rapporto conserva separatamente la differenza tra aperture per riconoscere la sensibilità alla PSF.

La calibrazione riguarda stelle sul campo e sul campione selezionati. Il residuo a 3″ comprende differenze di risposta angolare. Anche il risultato a 5″ può dipendere dalle ali della PSF. Il confronto non qualifica direttamente il fondo diffuso e richiede un controllo dopo convoluzione e sullo stesso supporto appaiato. Nessuna chiusura scientifica o prova nativa.

Riproduzione con `python -I -S -B calibra.py <radice-fonti> <scratch> <radice-FITS-H> <rapporto>`. Le due esecuzioni hanno prodotto SHA-256 18f4143c13d00a4c01324d549b49a05f5fcae230bc4e9e86b8175d84bc6ddcff.