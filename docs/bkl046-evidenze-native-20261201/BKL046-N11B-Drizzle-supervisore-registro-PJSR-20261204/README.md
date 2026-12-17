# BKL-046 N11B · Verifica incrociata del registro PJSR

Il supervisore della candidata lega il registro PJSR alla ricevuta numerica validata e al binding ricavato dal processo originale. Valida i due marker anche nel testo della finestra originale. L'host conserva il registro grezzo, il record con le impronte, il testo della finestra, l'immagine e la ricevuta numerica. Il supervisore ricontrolla i byte prima della chiusura e dopo l'uscita osservata. Un'alterazione successiva all'uscita impedisce la conferma terminale.

Il lettore rifiuta JSON incompleto o con chiavi duplicate, registri fuori misura o con UTF-8 invalido, e ricevute di un'altra sessione o di replica. I marker devono comparire una volta e nell'ordine previsto. Il lettore consente un prefisso stampabile fino a 128 caratteri per la marcatura oraria. La replica usa un prefisso UTC sintetico. La struttura prodotta da PixInsight va ancora verificata nella prova nativa.

Il collaudo ha esercitato 18 scenari. Nei tre rifiuti rilevabili soltanto dopo l'uscita era gia avvenuta la chiusura simulata, senza pubblicazione terminale. Nessuna chiamata di rilascio, ammissione canonica o esecuzione nativa. L'host Windows deve ancora fornire le letture dalla cartella custodita, il controllo dell'HWND e la persistenza effettiva delle evidenze. Il collaudo simula questi callback.
