# BKL-046 · R17-01 · Origine condivisa del budget

Il padre corrente crea LiveScopedNativeBudget prima di PREPARE. La proposta fornisce al padre l'origine campionata dal custode e mantiene i metodi originali della classe per i controlli cooperativi. L'origine è legata a operazione, prenotazione, identità del custode e durata fissata dal piano da revisionare. Il conteggio monotono è trasmesso come stringa decimale e l'orologio UTC conserva la precisione originale. Il custode applica il limite più prossimo fra i due orologi e rende persistente nell'istanza un'inversione osservata. L'ammissione e l'origine del messaggio devono essere già verificate dal canale di custodia.

Il banco riproduce un difetto aritmetico del costruttore esistente per un'origine monotona frazionaria. La candidata allinea l'origine monotona del custode per difetto al secondo intero. Questo evita il caso riprodotto e anticipa al massimo di un secondo il termine monotono rispetto al campionamento. Il termine UTC mantiene il flooring previsto dal codice esistente. Nessuna scadenza viene estesa o rigenerata dal padre.

I casi a orologio controllato respingono associazione a operazione diversa, modifica della durata, contatore con tipo errato, alias del tipo del PID, valori fuori griglia, scadenza monotona, scadenza UTC e inversioni dell'orologio. In due processi Python distinti su DSG-Shared, un passaggio JSON reale attraverso Node ha conservato i byte del messaggio. Il padre avviato in ritardo ha mantenuto origine e scadenza, e un padre avviato dopo la scadenza è stato respinto.

Il collegamento di replica non è il canale FD4/FD5 autenticato di produzione. La proposta non modifica il piano congelato, il launcher installato, gli orari di Windows o la prenotazione canonica. Resta da integrare l'origine con la custodia reale, l'annullamento del job e il budget approvato. Nessuna ammissione canonica e PixInsight chiuso.

Da un archivio estratto su DSG-Shared:

    python -I -S -B collauda.py replica.json
