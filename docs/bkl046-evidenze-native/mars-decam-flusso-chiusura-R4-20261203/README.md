# BKL-046 — flusso DECam fino alla chiusura sotto replica R4

Il ciclo chiama il percorso di chiusura mentre conserva osservazione della prenotazione, processo originale, connessione e ricevuta terminale. La liberazione dei file custoditi richiede l’uscita osservata sullo stesso processo. Il rilascio R4 resta all’operatore e avviene solo nel caso valido.

Su DSG-Shared un singolo testimone Qt ha attraversato profilo, scambio degli artefatti, Orion e M20 sulla sua pipe e ha chiuso la propria finestra ordinariamente. Il processo originale ha restituito codice 0 e la replica R4 ha emesso una ricevuta verificata. Un profilo alterato ha impedito Orion. Un permesso di chiusura scaduto ha lasciato viva la finestra al rifiuto. Entrambe le repliche negative hanno mantenuto la prenotazione.

Il codice R4 installato, il supervisore DECam, il canale Win32 e la chiusura grafica sono stati eseguiti. I permessi, il processo PixInsight e i prodotti scientifici sono stati sostituiti da fixture. Nessun avvio PixInsight o ammissione canonica. M20 rimane NEGATIVE_CAUSE_UNPROVEN.
