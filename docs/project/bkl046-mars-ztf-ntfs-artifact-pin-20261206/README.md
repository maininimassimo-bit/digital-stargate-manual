# BKL-046 — Identificativo NTFS per le ricevute Orione–M20

La candidata aggiunge alla custodia degli output ZTF un pin che deriva dalla coppia volume–identificativo file riletta dall'handle mantenuto aperto. Il digest e la lunghezza provengono dalla stessa lettura già verificata. La funzione ricontrolla l'identità attesa, il percorso e il contesto della richiesta. La baseline può emettere il pin dopo la verifica pre-MGC, e la rilettura finale conserva la stessa identità. Il controllo degli stadi usa un identificativo distinto per ciascun ruolo di artefatto e può quindi ammettere copie con gli stessi byte ma oggetti distinti.

Il collaudo usa NTFS nella VM, file di prova e un processo testimone. Verifica lettura sotto handle, identità stabile, rifiuto di richiesta estranea, hash alterato, hard link reale, rinomina concorrente e rilascio anticipato. Il processo testimone esercita il controllo di uscita. L'ammissione del coordinatore è simulata. I dati dei singoli file e gli identificativi non sono pubblicati nel riscontro.

Le foglie identity.xisf, treated.xisf e after.xisf sono nomi candidati. Il manifest finale e il ponte di produzione devono associarli alle emissioni autorizzate e usare il pin in tutti i ruoli richiesti, inclusa la cattura Gaia. Restano da qualificare il launcher, le firme e l'uso sul percorso nativo ammesso. Zero chiusure scientifiche.
