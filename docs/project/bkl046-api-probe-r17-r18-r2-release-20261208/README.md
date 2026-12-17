# BKL-046 · R17-02 · Rilascio R18 R2

Su DSG-Shared il banco usa il protocollo BIND_ORIGINAL/RELEASE del custode candidato R18 R2, con sorgente verificato per SHA-256, padre Windows reale e NTFS isolato su O:. Nel banco il controller attende l'uscita a zero del padre originale prima di intervenire sui record o di inoltrare l'unico RELEASE. Il custode applica il proprio controllo di uscita tramite l'handle originale.

| Scenario | Attivo dopo RELEASE | Ricevuta | Conferma |
| --- | --- | --- | --- |
| Caso integro | Assente | Presente e conforme | Presente |
| Sostituzione a byte identici, per ciascuno di active, acquired e original | Presente | Assente | Assente |
| Modifica in sede, per ciascuno dei tre record | Presente | Assente | Assente |
| Errore iniettato alla cancellazione dopo scrittura ricevuta | Presente | Presente e conforme | Assente |
| Risposta soppressa dopo il rilascio completato | Assente | Presente e conforme | Assente |

Il banco ha verificato l'identità NTFS e la firma SHA-256 dei file prima dell'invio e dopo l'esito per i record rimasti. Per ogni scenario con attivo presente, BKL-046, BKL-049 e BKL-051 sono state respinte dal custode candidato prima dell'inventario dei processi. Ogni scenario ha trasmesso un solo RELEASE. L'iniezione della perdita della risposta intercetta la sola emissione di LEASE_RELEASED, dopo il normale percorso di commit. L'iniezione della cancellazione modifica il solo metodo di disposizione nel processo di prova.

Il sorgente Node del percorso candidato R18 è incluso come riferimento statico. Il metodo release consuma una sola richiesta, attende la conferma e l'uscita regolare del custode, poi rilegge la ricevuta. Se la risposta è persa, il metodo conserva l'errore e il chiamante resta senza conferma. La sola presenza della ricevuta è comune ai due guasti e quindi non basta a dichiarare il rilascio. La riconciliazione operativa di un esito incerto richiede un riscontro sotto lock di ricevuta e attivo legato alla prenotazione originale, senza reinoltrare la richiesta. Il banco dimostra le transizioni del custode, mentre il percorso Node completo di perdita di risposta resta da collaudare. Nessun verbale di accettazione ARB/RQ è emesso.

Riproduzione su DSG-Shared, da copia estratta, con un nome di riscontro assente:

    python -I -S -B collauda.py riscontro-ripetizione.json O:\dsg-shared-runtime-v3

Nessun accesso al registro canonico, nessuna ammissione di produzione e nessun avvio PixInsight.
