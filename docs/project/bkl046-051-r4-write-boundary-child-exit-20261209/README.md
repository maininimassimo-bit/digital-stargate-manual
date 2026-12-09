# BKL-046/BKL-051 — arresto dei processi tra le scritture del registro R4

Due moduli vincolati per SHA-256 sono caricati da processi Windows distinti, su registri temporanei NTFS. Per ciascun modulo il test arresta il processo immediatamente dopo il flush di active.json e immediatamente dopo il flush della ricevuta di rilascio, prima della rimozione di active.json. I controlli positivi dello stesso banco completano il rilascio.

Nei quattro arresti la prenotazione rimane. Quando esiste la ricevuta, la sua presenza non consente una nuova acquisizione. Gli otto tentativi successivi dei due client sono respinti prima delle callback e tutti i record del registro restano identici. Le due repliche restituiscono lo stesso JSON.

Il banco esercita un arresto effettivo del processo ai confini scelti e usa callback e identità originali di prova. Restano aperti perdita di alimentazione, autorità e installazione di produzione. Non legge né modifica lo stato canonico, non richiede ammissione e non avvia PixInsight.