# BKL-046 — Consultazione della conoscenza v93 e v94

Il replay rilegge da due commit le copie degli addenda v93 e v94 della baseline 1.171. Sottopone le stesse 16 richieste al documento v93, a v94 isolato e a v94 con il predecessore verificato tramite SHA-256. I casi distinguono una risposta falsa da una richiesta per cui manca evidenza.

L'aggiunta v94 rende decidibili nove richieste. Quattro richieste già decidibili in v93 perdono il dato con v94 isolato e lo recuperano tutte leggendo anche il predecessore. Nel campione non emergono conflitti fra conclusioni già documentate e conclusioni della catena aggiornata. La prova respinge un'impronta del predecessore alterata e una versione di base difforme.

La consegna integrale del corpus resta indeterminabile nei due soli addenda consultati. Il rendiconto della consegna la mantiene aperta. Il replay prova la consultazione di fonti e la conservazione dei riferimenti, con selettori espliciti e perimetro congelato. Non confronta risposte di un modello, non contiene unità confermative indipendenti e non introduce chiusure scientifiche.
