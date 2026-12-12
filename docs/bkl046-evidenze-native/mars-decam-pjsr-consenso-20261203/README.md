# BKL-046 · Lettore PJSR del consenso Orion

Il produttore legge il consenso del padre dallo stesso oggetto File usato per attestare Orion. Legge quattro caratteri di lunghezza esadecimale e poi il numero esatto di byte ASCII, con un limite di 2.048 byte. Il JSON deve coincidere con il pacchetto canonico atteso per la prenotazione, il nonce, la sessione, il descrittore e la SHA-256 della risposta Orion. Il lettore consuma al massimo un consenso.

Il collaudo ha usato il serializzatore Python effettivo e un File PJSR simulato. Due repliche hanno accettato il consenso corretto. Prefisso corto, lunghezza eccessiva, corpo corto, hash difforme, chiave ripetuta, fase errata ed errore di lettura hanno impedito M20. In ogni scenario l’oggetto File è stato chiuso.

La prova nativa della classe File su named pipe resta necessaria. Il padre deve mantenere il limite d’attesa e chiudere la pipe in caso di arresto o perdita di autorità. Il registro R4 è rimasto trattenuto e PixInsight chiuso.
