# BKL-046 | Registro firmato del consumo del permesso RQ

La replica riusa la condizione sui file del banco v8 e le ACL con token ristretti. Un registro su C: conserva una riga di iscrizione e una riga di consumo. Le due righe sono firmate con una chiave Ed25519 effimera. La seconda indica l'impronta della prima e vincola entrambe al lotto e all'impronta del contesto. Il ruolo custode aggiunge la riga con l'accesso FILE_APPEND_DATA e la sincronizza. Il ruolo RQ legge il registro sotto impersonazione e verifica l'identità NTFS dell'handle effettivamente aperto. Il dossier di lavoro resta in una cartella temporanea su O:.

Nel caso di ripristino il proprietario di prova riporta il file del permesso allo stato disponibile mantenendo gli stessi byte e lo stesso identificativo dell'oggetto. Rimuove i tre marcatori di pubblicazione simulati. La precondizione sui file del banco v8 risulta disponibile e priva di riscontro, mentre le due letture del registro firmato ricostruiscono il consumo e bloccano la richiesta. L'altro caso positivo interrompe il processo con codice 74 subito dopo la scrittura sincronizzata del consumo, prima di rinominare il permesso. Anche in quel caso il lettore conserva il blocco.

Il caso vergine resta riconoscibile. Una riga troncata, una duplicata, una firma con chiave estranea e una firma valida su un contesto diverso vengono respinte. Il ruolo RQ riceve accesso negato quando tenta di aggiungere o sovrascrivere una riga.

La replica verifica il recupero se il registro indipendente dal permesso resta presente e integro. Usa due token impersonati dello stesso utente, chiavi effimere e un emittente di prova. Restano aperti il rollback del registro stesso e del suo contesto, le alterazioni concorrenti, la perdita di alimentazione e l'isolamento tra identità SCM. Il banco valuta la precondizione di recupero senza invocare la firma RQ, il coordinatore canonico o PixInsight.

Riproduzione su DSG-Shared con collauda.py usando il Python del firmatario e le opzioni -I -S -B. Sono necessari i sorgenti preesistenti della replica v8 e del banco ACL, verificati per impronta all'avvio.
