# BKL-046 MARS/ZTF — baseline, atlante e custodia del modello MARS

Il supervisore costruisce il descrittore MGC dalla baseline SPFC già custodita e autorizza il modello con scala 1024, canale R e l'atlante fissato. Richiede il profilo spettrale attestato e il consenso di continuazione per M20. Conserva console e modello tramite gli handle del padre. Per un modello riuscito, la custodia precede la rilettura PJSR e il padre confronta indipendentemente geometria e campioni con segno. Quando M20 non produce un modello, l'esito resta senza causa verificata in attesa del riscontro indipendente sulla console.

Il banco rilegge l'atlante effettivo MARS-DR2-1.0.3-s08.xmars da 1.759.519.553 byte, attraverso un handle in sola lettura. Usa XISF di laboratorio e il lettore indipendente della replica. Conferma un modello con valori di entrambi i segni per Orion e conserva il tentativo senza modello di M20. Controlla il rifiuto di baseline, atlante, profilo, consenso, modello o riscontro difformi. Il banco JavaScript esercita gli hook con supervisore simulato.

Restano il trasporto effettivo al padre durante MGC, la verifica nativa del trattamento Orion e della causa per M20, il collaudo SCM, le revisioni ARB e RQ e l'ammissione R4 per il pacchetto completo. PixInsight è rimasto chiuso.
