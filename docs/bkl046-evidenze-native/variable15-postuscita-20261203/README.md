# BKL-046 · Riscontro post-uscita del testimone Variable15

Il verificatore rilegge i sette file del collaudo WinForms sul registro R4 di replica. L’impronta del rapporto iniziale è stata ricavata dalla copia GitHub. I dati concordano su richiesta, prenotazione, PID, ora di creazione, sessione e finestra. L’ordine temporale osservato è chiusura ordinaria, uscita a zero e rilascio R4. Le impronte confermano la schermata 800 × 220, la console, la ricevuta, l’output compattato, la diagnostica e il sigillo numerico conservati.

Gli otto controlli negativi includono una ricevuta con altra prenotazione, un rilascio anticipato e un’operazione estranea. Per questi tre casi il test ricalcola anche l’impronta dichiarata, così da esercitare la verifica semantica. Il rapporto archiviato attesta l’uso dello stesso handle. Il verificatore controlla la coerenza di tale attestazione e dei file disponibili. L’archivio non contiene il binding completo né il sigillo diagnostico usati durante il collaudo. La verifica resta circoscritta al testimone e alla replica.

Per riprodurre, passare a verifica.py la radice dell’archivio originale, lo SHA-256 del rapporto iniziale pubblicato e un percorso di output assente. [Collaudo originale](../variable15-finestra-r4-replica-20261203/README.md)
