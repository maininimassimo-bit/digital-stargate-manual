# BKL-046 — Preparazione con custode R4 attivo v617

Node avvia un padre Python testimone dopo la prenotazione nel registro di prova. Il padre pubblica l'identità FD3, legge i record R4 durante la prenotazione e verifica una violazione di condivisione prima e dopo aver scritto i file della prova. I tre file vengono riletti e verificati dal padre e dal banco.

Nel caso positivo il registro di prova ha registrato il rilascio dopo uscita zero. Alterando solo l'impronta della richiesta nel messaggio al padre, il padre è terminato con codice 1, non ha creato la cartella di staging e il custode ha conservato la prenotazione di prova. Il collaudo ha usato il codice R4 installato e un registro isolato. Non è stato lanciato PixInsight.
