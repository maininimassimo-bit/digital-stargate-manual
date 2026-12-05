# BKL-046 — Correzione fotometrica per luminosità con CCD escluso

I 24 confronti precedenti hanno stimato uno scarto mediano in g su tre CCD e lo hanno applicato al quarto, lasciando r invariata. Questo incremento rilegge gli stessi residui e associa le magnitudini g PSF dai 16 cataloghi SkyMapper fissati. La corrispondenza richiede lo stesso identificativo Gaia DR3, l'oggetto SkyMapper e il CCD. Per ogni CCD escluso, la metà più luminosa e quella più debole sono valutate separatamente con lo stesso scarto, senza rifare la stima.

Il criterio RMS è soddisfatto in entrambe le metà per tutti i 24 CCD-visita. L'RMS g diminuisce tra 0,199 e 1,209 mag nella metà più luminosa e tra 0,169 e 1,249 mag nella metà più debole. Il colore g−r migliora in RMS in tutte le metà, mentre r resta identica. Su singole misure, l'errore assoluto del colore migliora in 542/563 casi nella metà luminosa e in 495/571 in quella debole.

Le 1.134 misure comprendono visite ripetute e non sono misure di stelle indipendenti. Le metà sono relative a ciascun CCD, quindi non fissano una soglia di magnitudine valida su altri campi. I dati erano già stati usati per analisi precedenti e il catalogo resta lo stesso. Nessuna prova nativa, qualifica di produzione o chiusura scientifica.
