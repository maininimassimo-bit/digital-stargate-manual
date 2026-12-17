# BKL-046 MARS/ZTF — consegna al padre dell'osservazione Gaia

L'adattatore PJSR usa la classe Gaia e consegna al padre i byte dell'osservazione prodotta dalla libreria v9. La pipe è dedicata alla prenotazione ed è derivata dal nonce. Il padre ricontrolla processo e ammissione durante il trasferimento, verifica lunghezza e SHA-256, valida il profilo dei quattro frammenti Gaia e i 17 coni, quindi rilegge l'artefatto con gli handle di custodia. Il client accetta la ricevuta solo se la risposta corrisponde al valore atteso dal launcher e ai byte inviati.

Il banco esegue il codice Gaia del pacchetto v9 e sostituisce la classe Gaia con una classe di laboratorio. Usa processi, pipe e handle Windows reali. Passa il caso nominale e respinge un frammento alterato, uno scope estraneo, un PID estraneo, la perdita dell'ammissione e una ricevuta sostituita. Il padre verifica il rifiuto della scrittura prima di emettere la ricevuta e la riapertura dopo l'uscita del testimone. I 17 coni sono interrogazioni simulate.

Restano l'integrazione con l'host PJSR completo, l'osservazione del catalogo Gaia nativo, gli stadi SPFC e MARS, il collaudo SCM e le revisioni ARB e RQ del launcher operativo. PixInsight è rimasto chiuso e nessuna ammissione canonica è stata richiesta.
