# BKL-046 · Legame assoluto della fixture CFA su DSG-Shared

La fixture è stata materializzata nella nuova directory O:/BKL046-Variable15-bound-20261203. Il programma valida l’archivio e il manifesto e sostituisce i due riferimenti relativi nei 96 sidecar XDRZ. Nei 96 casi la sostituzione inversa recupera esattamente i byte originali del sidecar. Tutti gli altri file sono identici ai membri dello ZIP.

Un secondo processo Python ha riletto e verificato 148 file, identità della directory, struttura, legami e manifesto finale. La copia del manifesto è stata verificata su H. I riferimenti sono specifici di quella directory su DSG-Shared. Se i file vengono spostati, occorre generare un nuovo legame.

Il programma accetta modalità materialize e inspect, l’archivio congelato e una directory dedicata su O. Questo collaudo non verifica la lettura dei sidecar da parte di PixInsight o la prenotazione R4. Nessuna prova, richiesta di ammissione o modifica al coordinatore è stata eseguita. [Controllo dei risultati](../variable15-verifica-ricevuta-20261203/README.md)
