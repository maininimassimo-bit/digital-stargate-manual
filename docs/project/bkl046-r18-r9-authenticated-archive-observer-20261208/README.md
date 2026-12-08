# BKL-046 · Ingresso autenticato per la riconciliazione R18 R9

Il custode R9 include l’osservatore in sola lettura. Il pacchetto del launcher autentica il descrittore e le fonti prima e dopo l’osservazione. Il ramo del CLI legge solo l’operazione e la prenotazione richieste, con l’impronta prevista di CURRENT. La configurazione proposta lega l’ascendenza del registro, il lock originale e la radice dell’archivio. La ricevuta lega anche FileId, dimensione e SHA-256 dei record acquired e original.

I test Python verificano un rilascio effettivo su NTFS in replica e respingono configurazione o custode alterati, configurazione senza l’osservatore e lock difforme. Il test Node usa un figlio simulato per verificare gli argomenti fissi e il rifiuto prima della creazione in caso di autorità mancante, pin difformi o CURRENT cambiato. Una risposta per altra prenotazione viene respinta dopo la chiusura del figlio. I pin proposti sono stati rilevati due volte in sola lettura su DSG-Shared, senza leggere contenuti del registro né modificare la configurazione.

Il soggetto è ed5aee056a464237f6f6235cac33020462eea7368aa3985211e72a3e09cd33b6. ARB ha verificato i 25 pin e approvato tecnicamente il solo osservatore. RQ indipendente opera sullo stesso perimetro. La fiducia operativa, il ciclo UI e la qualifica dello startup nativo sono distinti.

Con i byte R9 in replica, entrambi gli ingressi MARS hanno verificato 165 file e 57 pin e hanno respinto CURRENT alterato. R8 ha superato START con entrambi i testimoni mantenendo le prenotazioni isolate. Il banco equivalente R9 ha un riscontro separato. Nessuna installazione, ammissione canonica o esecuzione PixInsight.

Riproduzione su DSG-Shared con Python isolato per osservatore/collauda.py e Node per osservatore/collauda.cjs, passando ciascuno un nuovo percorso JSON. Il collaudo MARS usa node mars/collauda.cjs con il percorso di soggetto-r9/collauda.cjs.