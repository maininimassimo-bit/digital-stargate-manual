# BKL-046 · Riscontro firmato del broker anti-riuso v368

Il broker verifica le firme ARB e RQ, l'iscrizione e l'esatta autorizzazione ACQUIRE prima di creare il marcatore. La ricevuta include il nonce, le impronte del soggetto, dell'iscrizione e del permesso, la richiesta casuale del launcher e una scadenza breve. Il launcher verifica la firma con l'impronta della chiave pubblica del broker e consuma il riscontro una sola volta.

Due collaudi hanno usato un marcatore NTFS reale e chiavi temporanee. Hanno verificato il rifiuto con registro occupato, permesso scaduto, ricevuta alterata, richiesta o chiave diversa e riuso dopo perdita della risposta. Il broker di produzione richiede ancora un trasporto locale autenticato, installazione protetta, verifica del token del servizio e della custodia della chiave. Nessuna richiesta di ammissione canonica e nessun avvio PixInsight.
