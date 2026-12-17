# BKL-046 · Identità dell'archivio vincolata al comando R4

L'autorità del launcher candidato verifica che il contratto di storage sia presente nel descrittore con gli stessi pin, rilegge i byte e deriva l'identità NTFS della radice permanente. Il comando ammette l'identità ma usa un percorso fisso. Il custode confronta la radice prima della prenotazione e di nuovo attraverso il suo handle durante RELEASE. Il modo archivio è legato al passaggio di custodia del padre e all'identità BKL-051 già usata dal binding del probe; le altre invocazioni mantengono il proprio contratto.

Tre banchi coprono otto transizioni R4 in replica, sei verifiche dell'autorità Node e sette verifiche del comando. L'autorità respinge prima dell'avvio contratto non elencato, byte cambiati, overflow, percorso estraneo e storage non qualificato. Il comando rifiuta senza lease un'identità di radice errata. La sostituzione della sola radice dopo l'uscita del padre, conservando la stessa directory dell'operazione, trattiene la prenotazione senza ricevuta. I sette casi della prova integrata precedente conservano i risultati.

Il test del comando esercita il parsing del custode e sostituisce la radice e il registro solo nel punto di ingresso della replica. Il test Node intercetta la chiamata immediatamente prima della creazione del processo. Nessun aggiornamento del custode installato o della sua politica di produzione. Restano da comporre e far revisionare le nuove sorgenti comuni con il descrittore definitivo e il piano.

Riproduzione su DSG-Shared, da copia estratta, con Node del runtime Codex e Python 3.12:

    node banco.cjs replica.json O:\dsg-shared-runtime-v3
    node collauda-authority.cjs
    python -I -S -B collauda-cli.py