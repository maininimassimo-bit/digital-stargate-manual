# BKL-046 | Permesso di firma monouso nella replica RQ

La preparazione crea su C: un permesso associato al lotto. Il contesto fissa l'identità NTFS del contenitore e del singolo file. Il firmatario acquisisce prima l'attestazione del testimone. Quindi consuma il permesso rinominando il file sullo stesso volume, senza sovrascrivere una destinazione esistente. Rilegge il permesso consumato e ne confronta l'identità con quella fissata. Solo a quel punto pubblica e sincronizza gli intenti sui due volumi e li verifica prima della firma. [MoveFileExW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw)

Il recupero può trattare un lotto come nuovo soltanto se esiste il permesso originario disponibile e i fascicoli sono assenti. Se il permesso risulta consumato e i fascicoli sono assenti, mantiene il blocco. Se il permesso manca o viene ricreato con gli stessi byte ma con un'identità diversa, mantiene il blocco.

I 21 casi precedenti sono inclusi. Quattro casi aggiuntivi esercitano l'arresto con codice 74 subito dopo il consumo e prima della scrittura degli intenti, e la perdita di entrambi gli intenti e della ricevuta dopo la pubblicazione verificata. In quest'ultimo gruppo il permesso consumato viene, rispettivamente, conservato, rimosso o sostituito da un file disponibile con gli stessi byte e un FileId diverso. Nessuna prova invoca una seconda firma. Nel caso di arresto anticipato non viene invocata nemmeno la prima.

I dati sono su C: e O: in cartelle temporanee di DSG-Shared, con chiavi effimere e un solo account Windows. Il test copre perdite di file e terminazioni di processo. Il rollback coerente che ripristina lo stesso oggetto NTFS nello stato disponibile, le alterazioni concorrenti durante le letture per nome, la separazione SCM e la perdita di alimentazione restano da qualificare. Nessuna ammissione R4, nessun accesso al registro canonico e nessun avvio PixInsight.

Riproduzione su DSG-Shared con collauda.py usando il Python del firmatario e le opzioni -I -S -B.
