# BKL-046 · R17-01 · Custodia e creazione nello stesso processo

Il fascicolo R17 richiede una custodia originale verificabile dal processo che avvia PixInsight e una prova al confine della chiamata nativa. Il riesame successivo evidenzia un secondo confine, fra pubblicazione del permesso e primo effetto del figlio. I due confini richiedono evidenze proprie.

Il banco esegue la classe Lease del coordinatore R18 R2 verificato per SHA-256, con il lock NTFS originale della replica. Il processo Python che acquisisce la prenotazione è l'unico attore autorizzato nel banco a invocare Popen. Nessun handle del lock viene ereditato dal figlio. Il controller osserva il figlio tramite un handle associato a PID e FILETIME. L'unico effetto del figlio innocuo è creare un file di prova quando il controller apre una barriera nel lotto isolato. Si esercita inoltre serve del coordinatore originale per tre richieste concorrenti per scenario.

| Scenario | Processo figlio | Effetto | Seconda richiesta BKL-046, BKL-049 e BKL-051 |
| --- | --- | --- | --- |
| Titolare vivo | Creato e uscita verificata | Osservato | Lock occupato |
| Titolare terminato alla barriera prima di Popen | Assente | Assente | Prenotazione precedente trattenuta |
| Titolare terminato dopo la creazione e prima dell'effetto | Vivo alla richiesta concorrente, poi uscita verificata | Osservato | Prenotazione precedente trattenuta |

Il banco ha confrontato identità NTFS e SHA-256 dei due record creati dalla Lease a inizio e fine. Non esercita BIND_ORIGINAL né il rilascio, ambiti che richiedono i tre record e il relativo contratto. Nessuno scenario ha prodotto una ricevuta di rilascio.

La coesistenza della custodia e di Popen nello stesso processo rimuove il passaggio fra il controllo di un custode esterno e la chiamata effettuata da un padre distinto, a condizione che il titolare sia l'unico attore autorizzato alla chiamata. Il caso con il figlio già creato confuta l'estensione automatica della garanzia agli effetti di quel figlio. Il coordinatore ha comunque respinto tutti i concorrenti anche dopo la riapertura del lock quando il figlio era ancora vivo. Il launcher installato usa un contratto di proprietà diverso. Questa replica non modifica quel contratto e non qualifica i confini immediatamente interni alla chiamata Win32, la pubblicazione, il rilascio o il PJSR.

Per un nuovo riesame R17-01 il piano deve fissare due condizioni: chi possiede contemporaneamente ammissione e facoltà di creazione, e quale autorità autorizza il primo effetto e le operazioni successive. Se si richiede vita continua del custode originario, il permesso persistente corrente non soddisfa la condizione osservata. Se la continuità è definita come titolarità esclusiva trasferibile, il piano deve rendere esplicito il punto di trasferimento, precisamente quale istanza può continuare e la relativa decisione ARB/RQ. Il mantenimento della prenotazione esclude una seconda ammissione osservata, senza autorizzare il primo effetto per inferenza.

Riproduzione su DSG-Shared, in un volume NTFS O: e con riscontro assente:

    python -I -S -B collauda.py riscontro-ripetizione.json O:\dsg-shared-runtime-v3

Prova svolta in replica senza accesso al registro canonico, richieste di ammissione di produzione o avvio PixInsight.
