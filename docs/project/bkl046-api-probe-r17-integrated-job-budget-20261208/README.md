# BKL-046 · Integrazione in replica del budget nel canale di custodia

Il banco riusa l'adattatore Node e il protocollo R18 R2 su una replica NTFS. Durante BIND_ORIGINAL il custode fissa l'origine del budget legata a operazione, prenotazione e identità del custode. Il trasporto candidato trasmette su FD4 il Job Object temporaneo e il pacchetto del budget. Il padre verifica il perimetro e la durata, inizializza il budget originale senza spostarne la scadenza e risponde su FD5 con l'impronta SHA-256 del pacchetto. Il mittente verifica l'impronta prima di restituire la conferma. La durata del ricevente è fissata separatamente come parametro della prova.

Il custode osserva entrambi gli orologi in un thread e chiude il proprio Job Object alla scadenza. Il padre riduce il proprio handle temporaneo prima della ripresa e verifica il budget prima di creare e prima di riprendere il testimone. La verifica del rilascio attende comunque l'uscita del padre originale.

| Caso | Conferma FD5 | Testimone | Rilascio |
| --- | --- | --- | --- |
| Budget vivo | Accettata | Creato e ripreso, uscita verificata | Confermato in replica |
| Budget scaduto prima della ricezione FD4 | Respinta | Assente | Prenotazione trattenuta |
| Budget scaduto dopo la creazione | Accettata prima della scadenza | Creato sospeso, uscita osservata senza ripresa | Respinto anche con uscita a zero |
| Durata alterata | Respinta | Assente | Prenotazione trattenuta |

L'innesto del custode e l'invio della durata sono componenti del banco. Non costituiscono un nuovo trust anchor operativo. Resta necessario congelarli insieme al launcher scientifico effettivo, autenticare la durata tramite il piano e sottoporre la composizione a riesame. La cattura privilegiata dello startup PixInsight, i confini di scrittura e rete, la perdita del padre con figlio già in esecuzione e le garanzie durante CreateProcessW restano aperti. Il registro canonico e PixInsight sono rimasti fuori dalla prova.

Ripetere da archivio estratto su DSG-Shared, con Node, Python del firmatario e il sorgente FD3 R17 fissato dal banco:

    node banco-integrato.cjs replica.json O:\dsg-shared-runtime-v3

prepara-banco.py riproduce le modifiche della prova dai byte fissati.
