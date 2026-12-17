# BKL-051 F06 — Verifica in ingresso del documento di fiducia

Nelle directory F06 di staging esaminate su DSG-Shared, le sei occorrenze del protocollo DSG_BKL051_F06_TRUST_V2 sono documenti di collaudo o revisione tecnica. I sei documenti sono canonici e contengono complessivamente 24 chiavi pubbliche distinte. Nessuno presenta un'attestazione di produzione. La ricerca riguarda le directory F06 della VM e i percorsi di progetto esaminati, non eventuali canali esterni.

Il verificatore usa il lettore della candidata e riceve separatamente lo SHA-256 atteso. Verifica i byte canonici, quattro chiavi Ed25519 pubbliche distinte e l'assenza di chiavi già censite come fixture. Un documento corretto per struttura e impronta può superare il controllo tecnico anche se la provenienza non è attestata. Il verificatore non decide chi abbia il ruolo né firma attestazioni.

Sei casi ripetuti due volte con riscontro identico. Il percorso di ingresso CLI respinge inoltre un documento di revisione con impronta esatta e un indice di fixture con pin errato.

Per riprodurre usare il Node fissato per F06 e una copia verificata dello script su O:. In modalità intake, passare nell'ordine il percorso assoluto del modulo authority.cjs della candidata, il documento pubblico, l'impronta ricevuta sul canale autenticato, impronte-fixture.json e il suo SHA-256 `408e5a5b37f7ded1717c2e6dd799d460fa432390a726d9c25dfa109279e343ff`. Il programma restituisce impronte e contatori, senza stampare le chiavi. Le chiavi private non sono richieste.

Il bootstrap definitivo dipende ancora dal documento pubblico attestato e dalla sua impronta. Nessuna modifica al coordinatore, ammissione o esecuzione PixInsight.
