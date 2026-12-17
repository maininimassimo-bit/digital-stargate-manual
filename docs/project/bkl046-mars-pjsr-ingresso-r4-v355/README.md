# BKL-046 · Ingresso e uscita del testimone con R4 v355

Il padre associato al coordinatore R4 prepara e tiene in custodia lo script PJSR, quindi usa il percorso dell'argomento -r per il testimone Qt. Il testimone rilegge lo script con QFile e ricava dai byte verificati il nome del canale e il frame. Il padre autentica il PID originale, individua la finestra, ne richiede la chiusura ordinaria e verifica l'uscita. Il coordinatore ha registrato il rilascio dopo l'uscita del padre.

Il digest errato, il titolo errato, la modifica del record attivo e il rilascio richiesto mentre il padre era vivo hanno lasciato trattenute le prenotazioni delle rispettive repliche. Il registro canonico è rimasto invariato. Il testimone riproduce la lettura del file e il protocollo. L'esecuzione dello script nel motore PJSR di PixInsight resta da provare con un'ammissione reale.
