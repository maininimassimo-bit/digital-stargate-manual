# BKL-046 | Aperture e sensibilità al fondo su DECam

Sul campione selezionato nella prova PSF, 24 sorgenti candidate di NGC 1291 e 25 di NGC 253 superano le verifiche di aperture e anelli in tutte e tre le esposizioni r da 90 s. Le aperture usano raggi di 3 e 5 pixel, pesi da una griglia 8×8 per pixel e un fondo locale da anello. Il protocollo blocca le coordinate celesti e le riproietta separatamente nelle tre visite. [Riferimento sul metodo di fotometria di apertura](https://photutils.readthedocs.io/en/3.1.1/user_guide/aperture.html)

Nella seconda visita il rapporto F3/F5 scende rispetto alla prima di 19,35 punti percentuali mediani appaiati per NGC 1291 e di 10,61 per NGC 253. Cambiare l'anello modifica il flusso F5 di una mediana assoluta compresa tra 0,85 e 3,21% nelle sei visite. Gli intervalli bootstrap sono condizionati al campione precedente. Il risultato non stabilisce un riferimento fotometrico assoluto o cromatico.

La replica ha prodotto lo stesso JSON byte per byte. I rapporti completi e gli avvisi FITS sono archiviati. L'ancora MARS resta assente, R4 non ha ricevuto richieste e PixInsight è rimasto chiuso.
