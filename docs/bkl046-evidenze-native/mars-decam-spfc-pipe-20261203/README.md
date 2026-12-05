# BKL-046 · Riscontro SPFC sulla pipe prima della risposta MGC

Il padre riceve dal PID originale, sulla pipe aperta per il tentativo, il nome del campo, la dimensione e l’impronta dello XISF calibrato. Valida i legami con richiesta, invocazione, sessione, prenotazione, nonce e descrittore. Richiede la verifica indipendente allo stesso lettore in custodia che dovrà confermare il prodotto alla fine. Invia il riscontro solo dopo una nuova verifica di identità e ammissione.

Due repliche con Qt e custodia simulata hanno legato la richiesta anticipata alla risposta finale. Un nonce errato ha fermato la sequenza prima della verifica SPFC. Una risposta finale con un’impronta XISF diversa ha bloccato tutte le letture finali anche dopo un riscontro anticipato valido.

Il collaudo di questo collegamento ha usato il solo campo Orion. Il produttore PJSR deve ancora inviare la richiesta e leggere il riscontro. Il controllo completo Win32 dei pixel e del WCS è stato verificato separatamente nella candidata di custodia pre-MGC. Nessuna esecuzione PixInsight, ammissione reale o chiusura scientifica.
