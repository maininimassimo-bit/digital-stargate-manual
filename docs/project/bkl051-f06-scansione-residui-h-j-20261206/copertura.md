# BKL-051 — riconciliazione delle scansioni H: e J:

Nelle due directory in cui la ricerca per nome era scaduta, la nuova scansione ha selezionato i candidati anche per lunghezza e li ha identificati con SHA-256. Su J: si è conclusa senza errori nel perimetro dei file ordinari e senza corrispondenze. Su H: ha recuperato l'originale della specifica XISF e si è fermata al limite temporale, con 3.202 directory ancora in coda e 852 errori registrati. I membri degli archivi e gli oggetti Git sono fuori da questo passaggio.

L'originale recuperato porta il totale a 2.725 oggetti su 2.749. Dei 26 percorsi storici ancora senza oggetto, 12 sono registrati sotto DSG051-CAL-R5 e 12 sotto DSG051-CAL-R6. I due rimanenti sono registrati sotto DSG051-CAL-F01-R1 e DigitalStarGate. Le copie e i dettagli di diagnostica rimangono su K:.

Gli 846 errori Win32 3 riguardavano percorsi lunghi tra 256 e 289 caratteri. Si sono riprodotti su 80 percorsi. La sintassi UNC estesa, per gli stessi percorsi e con gli stessi permessi, ha consentito di enumerare 76 directory e leggere quattro file del campione. Una nuova scansione con il percorso esteso è in corso. Il replay nativo BLU06 resta aperto.

La riconciliazione dei due rapporti legge a sua volta i byte delle corrispondenze, verifica gli SHA-256 e conta una sola volta gli oggetti rinvenuti su entrambe le condivisioni. Le due repliche coincidono con SHA-256 7e22dfdcaa89e1d75958b1f1cb9fbcbdb4ef9bc6afeb2449ddcbd022ccc76192. Un collaudo con copie di prova ha verificato la deduplicazione, la conservazione dello stato incompleto in presenza della scadenza e il rifiuto di un file alterato.
