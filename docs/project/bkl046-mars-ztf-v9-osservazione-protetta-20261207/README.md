# BKL-046 MARS/ZTF v9 — osservazione indipendente del permesso

Il vault rilegge una dichiarazione Ed25519 che contiene l'impronta e i byte del permesso in attesa. La chiave dell'osservatore è distinta da quella dell'operatore e vincolata da un'impronta fornita dalla policy protetta. La dichiarazione è utilizzabile per un massimo di cinque secondi. Il client verifica operazione, prenotazione, sessione e grant, e confronta i record R4 correnti prima e dopo la verifica della firma. Il vault confronta i byte con la richiesta di firma prima di decifrare la chiave e di nuovo prima di restituire la firma.

Il collaudo ha usato due chiavi Ed25519 indipendenti ed effimere, processi Node reali e DPAPI CurrentUser. Il caso nominale ha prodotto una firma verificata. Sono stati respinti una firma dell'operatore in veste di osservatore, una dichiarazione scaduta, una prenotazione estranea, un'impronta del corpo incoerente, una chiave condivisa e un record R4 cambiato.

Il collaudo non attesta la chiave dell'osservatore di produzione. Restano da qualificare la fonte protetta degli eventi e il servizio SCM con il suo token effettivo. Il registro canonico e PixInsight restano fuori dal collaudo.
