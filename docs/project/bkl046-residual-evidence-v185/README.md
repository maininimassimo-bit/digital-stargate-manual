# BKL-046 · Apertura del client PJSR con conferma del contesto

Il client invia il frame zero prima di aprire il deposito. Confronta il digest del contesto e la generazione R4 con i valori ottenuti dal supervisore. Solo una conferma esatta abilita la sequenza di apertura, scrittura delle sentinelle e rilettura. I percorsi dell'helper e del contesto restano vincolati al perimetro della prova. La chiusura dello standard input è condivisa e idempotente fra client e chiamante.

Il collaudo con API PJSR simulate e deposito reale su O ha riprodotto la sequenza completa di quattro messaggi. Un digest di consegna diverso o una generazione diversa hanno fermato il client dopo il primo messaggio. Gli altri casi hanno coperto autorità mancante, helper estraneo, sentinelle errate e problemi di avvio o uscita. Nessuno scenario ha chiamato DrizzleIntegration.

Il protocollo corrisponde all'endpoint verificato su pipe reali in v184. Restano da predisporre il pacchetto eseguibile con l'host effettivo, la revisione indipendente e l'ammissione. Nessuna esecuzione PixInsight o ammissione.
