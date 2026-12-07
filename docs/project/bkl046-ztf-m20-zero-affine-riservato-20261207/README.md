# M20 ZTF · Trasferimento spaziale dello zero fotometrico affine

Il controllo riproduce le cinque coppie e quattro partizioni precedenti. Per ciascun modello PSF, il piano affine e lo zero scalare sono entrambi stimati sulle 15 stelle di calibrazione. La verifica usa le 15 stelle riservate. Il fit affine ha rango tre in tutti i casi e riduce o mantiene l'errore quadratico medio in calibrazione.

| Modello PSF | Piano affine con mediana assoluta minore sulle stelle riservate | Piano affine con P90 minore |
| --- | ---: | ---: |
| Empirica | 6/20 | 3/20 |
| Gaussiana, larghezza del log | 3/20 | 4/20 |
| Fattore fisso di Orione | 3/20 | 5/20 |
| Fattore locale | 4/20 | 5/20 |

In 100 delle 300 occorrenze riservate, la leva della previsione supera quella massima del campione usato per il fit. I conteggi condividono stelle e visite e descrivono il trasferimento tra i semipiani di questo campo. Il peggioramento sulle stelle riservate nonostante il minore errore di calibrazione lascia aperta la verifica di modelli spaziali su altre visite e con copertura più ampia. La calibrazione assoluta e il confronto PixInsight nativo restano da verificare.

Due esecuzioni hanno prodotto lo stesso JSON. Per riprodurre, passare ad affine.py gli argomenti di zero.py e aggiungere come ultimo argomento la cartella di quello studio.
