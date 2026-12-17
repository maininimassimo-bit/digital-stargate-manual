# BKL-046 · Padre dell'istanza grafica IGAPS

Il padre conserva l'handle originale dall'avvio alla fine. Richiede la prenotazione corrente e l'autorizzazione per avvio, consegna e chiusura. Prima della consegna controlla che richiesta, prenotazione, soggetto e ammissione corrispondano al contesto del padre. La verifica GUI usa la stessa identità PID, FILETIME, sessione e HWND per invio, lettura della console, acquisizione e chiusura ordinaria.

Due repliche usano un controllo WinForms che registra il comando e mostra il marcatore nella propria console. Il percorso positivo osserva l'uscita zero sullo stesso handle conservato prima della consegna. I casi di prenotazione persa, soggetto estraneo e chiusura negata restano trattenuti. La pulizia dei test chiude i soli testimoni dopo la verifica del risultato.

Il codice include la funzione di avvio con l'eseguibile PixInsight fissato, usata dal padre solo dopo la verifica della prenotazione e dell'autorizzazione. Il collaudo usa il testimone, con sigillo e dati del registro simulati. Il padre deve ricevere i controlli di produzione dal launcher autenticato. Restano la revisione e l'ammissione per qualificare il provider Qt reale. PixInsight non è stato avviato.
