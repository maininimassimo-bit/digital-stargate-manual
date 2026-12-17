# BKL-046 MARS/ZTF — risoluzione del piano sui record R4 della replica

Il risolutore del piano v9 è stato eseguito nel padre originale della replica R4. Ha confrontato sessione, PID e impronte con il registro isolato e gli handle originali. Una firma Ed25519 con chiave effimera di laboratorio autentica il mandato di prova. Il risolutore ha respinto una richiesta alterata e un'impronta diversa del record originale.

Nel caso nominale sono stati riletti 13.766.924.000 byte da otto file attraverso handle in sola lettura. Le impronte coincidono. Gli handle sono stati trattenuti per la risoluzione e la rilettura di R4. Una riapertura in scrittura durante la custodia è stata respinta. Il banco ha poi attraversato la ricevuta Orion–M20 e ottenuto il rilascio del registro isolato dopo l'uscita del padre.

Il test usa una firma di laboratorio, valori di orientamento della fixture e stadi scientifici simulati. La firma canonica, la custodia degli ingressi durante una futura elaborazione nativa e il collaudo SCM restano aperti. Il registro canonico è rimasto invariato. Nessuna ammissione canonica o esecuzione PixInsight.
