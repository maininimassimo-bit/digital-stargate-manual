# Runtime di deployment DECam R5 con scadenze separate

Il pacchetto del servizio di firma emette il mandato per il dispatcher operatore corretto. Il pacchetto riprende la versione precedente verificando SHA‑256 e inventario e aggiorna tutte le impronte dalla generazione del mandato al dispatcher del servizio di firma.

- Manifest del runtime `1e55fb36c207c5ccecd978bda17c7bfba5dcaf6188b6d1c33a911738a779f64c`
- ZIP del runtime `64610d62e7f528e80e2cbe9b9b3ed87eb04762b80f80a67781b72633d22550d6`
- Manifest operatore `3a48755453cb0d939bd313646219ebfd9e3f2ca9897c018693824fb448a904ce`

In replica il verificatore operatore ha accettato il mandato emesso dal pacchetto di deployment. I due pacchetti sono stati estratti in directory separate. Il mandato ammette una finestra di consegna di al massimo 60 secondi. Il verificatore ricava la scadenza dell'autorità operativa dai documenti firmati. Il collaudo ha anche verificato il rifiuto del riuso del mandato dopo la ricreazione del firmatario, delle alterazioni e di un'attestazione assente.

Il collaudo usa chiavi effimere e una prenotazione simulata. L'avvio amministrativo e l'installazione richiedono ancora l'allineamento delle relative impronte e il collaudo integrato. Nessuna richiesta al coordinatore canonico e nessun avvio di PixInsight in questa prova.
