# BKL-046 MARS/ZTF — trasporto PJSR delle richieste XSPD

La candidata collega l'esportatore XSPD al lettore di named pipe già presente nel bundle PJSR. Le richieste di preparazione, rilettura e custodia passano sullo stesso endpoint di profilo. L'adattatore ferma gli scambi in caso di perdita di ammissione o risposta irregolare. Le risposte usano il prefisso di quattro caratteri e il limite di 2 KiB del lettore PJSR.

La replica usa il lettore PJSR esatto in Node con un adattatore dell'API File. Il supervisore ha custodito quattro esportazioni nel caso nominale e ha respinto una QE alterata, la modifica dei byte prima della custodia e un peer estraneo. Le due repliche producono gli stessi byte. La pipe, i file e gli handle del processo sono reali.

FilterManager e l'API File di PixInsight restano simulati. Il launcher nativo deve fornire l'endpoint XSPD e la verifica live R4, poi collaudare il trasporto effettivo nella sessione ammessa. Nessuna ammissione canonica o esecuzione PixInsight.
