# BKL-046 · Identità del produttore su Windows v348

Il padre confronta il PID che Windows associa alla connessione con l'identità riletta dall'handle mantenuto all'avvio. Ogni frame è vincolato a fase, invocazione, operazione, prenotazione, sessione, richiesta, nonce, descrittore e impronta della risposta. Dopo la lettura vengono ricontrollati la connessione, l'ammissione e l'handle.

Il collaudo ha osservato due fasi valide dallo stesso processo testimone. Un altro processo con la stessa immagine e sessione è stato respinto prima di leggere il frame. Sono stati respinti anche il nonce alterato, l'ammissione perduta, il silenzio oltre il limite e il replay. Le due repliche hanno restituito gli stessi byte. Il registro R4 è rimasto stabile.

Il client era Python e l'ammissione era simulata. Resta da qualificare il collegamento effettivo del produttore PJSR alla pipe e il flusso autenticato su PixInsight. Nessuna prova nativa o chiusura scientifica.

Fonte [GetNamedPipeClientProcessId](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-getnamedpipeclientprocessid).
