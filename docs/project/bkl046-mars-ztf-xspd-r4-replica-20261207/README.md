# BKL-046 MARS/ZTF — custodia dei profili SPFC nella replica R4

La replica utilizza il codice R4 installato, il registro isolato, il lettore Gaia e lo stesso supervisore che custodisce gli XISF e la ricevuta terminale. Le quattro esportazioni simulate del profilo vengono rilette dai rispettivi handle NTFS. Le riletture Orion precedono la prova che autorizza M20. Le riletture M20 precedono l'accettazione del terminale.

Tutti i 14 esiti precedenti sono conservati. I quattro casi aggiunti distinguono QE alterata o sessione estranea in Orion, che bloccano il consenso, da QE alterata o esportazione assente in M20, che bloccano il rilascio. Il caso nominale conserva quattro riletture, ricevuta terminale e rilascio dopo l'uscita del padre.

Le esportazioni, l'inventario scientifico e il modello MARS sono simulati. Il banco verifica l'ordine dei controlli rispetto a consenso e terminale. La cronologia delle chiamate FilterManager e SPFC deve essere osservata nella prova nativa. Il registro canonico è rimasto invariato, senza ammissioni canoniche o avvii di PixInsight.

Il runner riproduci.ps1 usa una nuova cartella su O: e un rapporto di destinazione assente.
