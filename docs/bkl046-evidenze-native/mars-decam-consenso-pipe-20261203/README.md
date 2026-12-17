# BKL-046 · Consenso Orion sulla stessa pipe

Il padre inoltra il consenso M20 sullo stesso handle sul quale ha autenticato la risposta Orion. Prima e dopo la scrittura ricontrolla ammissione, identità del processo, PID della connessione e ordine delle fasi. Il pacchetto è monouso e vincolato alla SHA-256 dei byte risposta Orion.

Il client QFile attendeva ancora byte con la prima lettura a lunghezza massima. Il protocollo candidato usa ora un prefisso ASCII esadecimale di quattro byte e una seconda lettura della lunghezza dichiarata, con limite di 2.048 byte. In due repliche il testimone ha ricevuto il consenso atteso ed è passato a M20. Un digest diverso e la perdita di ammissione hanno impedito la pubblicazione del consenso e il passaggio a M20.

Il trasporto NTFS, i prodotti scientifici e l’autorità R4 non fanno parte di questo collaudo di ritorno. Il client era Qt, l’ammissione era simulata e il registro canonico è rimasto invariato. Il lettore PJSR e il percorso nativo completo restano da qualificare.
