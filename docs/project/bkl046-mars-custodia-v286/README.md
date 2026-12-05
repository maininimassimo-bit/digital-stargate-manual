# BKL-046 | Pacchetto protetto per il firmatario MARS

V10 prepara il firmatario, le dipendenze operative e Qt per un percorso dedicato in Program Files. Il bootstrap rilegge l'inventario e le ACL prima di importare il firmatario. L'installatore prepara una cartella protetta, verifica ogni copia e pubblica il pacchetto completo attraverso un rename sullo stesso volume.

Sono stati riletti 2.500 file. Il bootstrap ha respinto l'avvio del firmatario dall'area di staging scrivibile. L'installatore è stato controllato in sola ispezione. La sessione corrente non dispone del token amministrativo e Program Files non contiene ancora il pacchetto. Nessuna chiave operatore emessa e nessuna richiesta R4.

Restano installazione protetta, verifica sul percorso finale e riesame indipendente prima delle prove console native.
