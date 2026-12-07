# BKL-046 MARS ZTF v9 — chiusura legata alla ricevuta terminale

Il padre attende tutti i canali e confronta l'impronta del record terminale con l'esito del supervisore. Un lettore separato verifica la trascrizione canonica, la catena continuazione–dichiarazione–ricevuta–rilettura e il collegamento al PID, al FILETIME, alla sessione e al piano firmato. Prima di ogni passaggio che può condurre a WM_CLOSE vengono riletti il registro, il record terminale custodito, l'identità di processo, la finestra e il frame. La richiesta firmata include le impronte della ricevuta e del frame. L'uscita è verificata con l'handle tenuto dal padre.

Il collaudo ha usato finestre Qt, PID e handle Windows reali, una trascrizione di prova e chiavi Ed25519 effimere. La chiusura ordinaria validata ha ottenuto una decisione di rilascio del testimone. Una rilettura alterata e un PID diverso hanno fermato l'operazione prima del permesso. La modifica della trascrizione dopo il consumo del permesso non ha inviato WM_CLOSE. Il registro R4 canonico non è stato usato.

La chiusura automatica copre l'esito NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW già previsto dal contratto. Una diagnosi inconcludente conserva l'evidenza per revisione. Restano da qualificare la cattura effettiva di PixInsight, il collegamento all'autorità delegata e l'esecuzione col coordinatore R4. Nessuna prova scientifica è stata avviata.
