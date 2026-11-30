# BKL-046 · Sequenza Drizzle centrata collaudata offline

Il componente riceve un'identità di processo e prenotazione dall'host. Rilegge il fascicolo e verifica le impronte degli ingressi prima di chiamare il processo. Per ciascuno degli otto bracci registra l'intento, cattura i due piani e rilegge la ricevuta prima di chiudere le viste identificate. Tra i bracci rispetta una richiesta di arresto. Un errore trattiene le evidenze e ferma la sequenza.

Il collaudo Node ha eseguito undici scenari con un oggetto simulato. Il percorso completo ha compiuto otto chiamate simulate. L'arresto richiesto si è fermato dopo il primo braccio salvato. Quattro casi sono stati respinti prima della prima chiamata e cinque anomalie si sono fermate alla prima chiamata senza chiudere le viste del braccio fallito.

Il componente non include un programma di avvio. Prima dell'esecuzione devono essere qualificati l'host che verifica la prenotazione R4, la cattura delle viste legata al processo originale e la persistenza esclusiva delle ricevute. Il collaudo non ha avviato PixInsight e non ha chiesto l'ammissione.
