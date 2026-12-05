# BKL-046 · Aggiornamento del file di conoscenza per N11B

Il supplemento collega le prove archivistiche di N11B ai 25 assi e ai 19 criteri finali del [rendiconto BKL-046](../rendiconto-criteri-demcels-r4-20261203/). I criteri restano aperti. Il JSON conserva le impronte delle evidenze rilette dai due archivi fisici e dalla PR, ancorate a un commit.

- Le due pose WFPC2 conservano il segno del contrasto nei casi appaiati. La verifica del riferimento fotometrico riproduce PHOTFLAM entro lo 0,001%. L'incertezza sulla separazione del continuo e delle righe lascia aperta la calibrazione assoluta.
- Correggendo la traslazione locale ACS di 0,350″, il divario tra visite diminuisce del 78,5% a 3″. Cinque dei sei riquadri di continuo esclusi dal fit migliorano.
- A 3″ il segno resta negativo con tutte le esclusioni e le PSF gaussiane provate. A 5″ il segno diventa negativo in entrambe le visite se si esclude il quadrante x+y−. La dipendenza dalla porzione di campo va conservata quando si confrontano pipeline o si combinano visite.
- Due sorgenti compatte passano i controlli in tutte e otto le immagini. Servono un campione stellare abbinato più ampio, propagazione dell'incertezza e una prova nativa con gli stessi ingressi congelati.

Questo aggiornamento fornisce un riferimento riproducibile per fondo diffuso, risposta spettrale e PSF. Registra zero chiusure scientifiche e zero nuove esecuzioni native.
