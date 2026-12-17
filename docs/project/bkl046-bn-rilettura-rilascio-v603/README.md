# BKL-046 — Rilettura del rilascio R4 v603

Il lettore usa il blocco esclusivo R4 già presente, aperto in lettura. Verifica le impronte di acquisizione e del record originale raccolte durante il binding e controlla che la ricevuta ripeta l'acquisizione, registri uscita zero e abbia una data coerente. Restituisce i byte esatti per il dossier. La modalità canonica controlla anche l'impronta di CURRENT.json.

La verifica su DSG-Shared ha riletto i cinque casi v602, inclusa la risposta persa dopo il rilascio. Ha distinto sette condizioni aggiuntive, fra cui ricevuta presente con active.json ancora della stessa prenotazione, contesa del blocco, prenotazione successiva e record alterati. L'esecuzione v603 ha letto solo i registri di prova. Il classificatore non autorizza avvii o rilasci.
