# BKL-046/BKL-051 — contesa tra R18 e F06 su replica NTFS

Due processi Windows distinti usano lo stesso registro temporaneo. Sia con F06 titolare sia con R18 titolare, il concorrente riceve Win32 32 senza alterare active.json. Dopo il rilascio, l'altro percorso può acquisire e rilasciare. Un errore del padre o un rifiuto della custodia lasciano il record originale trattenuto e impediscono una nuova acquisizione. Il rifiuto F06 al preflight lascia invece il registro libero.

Le due esecuzioni dei sei scenari coincidono. Il modello usa callback di prova e, per la verifica del rilascio R18, un record originale sintetico. La prova esercita il lock Windows effettivo e la logica sui record, ma non qualifica i mandatari di produzione, il binding del processo scientifico né il coordinatore canonico. Nessuna ammissione o esecuzione PixInsight.

Riproduzione con verifica.py, i due moduli esatti identificati nel riscontro e un nuovo percorso per il JSON. Il programma crea e rimuove solo le proprie directory temporanee isolate.