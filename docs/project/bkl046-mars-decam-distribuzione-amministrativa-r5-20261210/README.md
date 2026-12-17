# Distribuzione protetta del controllore DECam R5

L'archivio deterministico contiene 44 file. Include la composizione revisionabile, le dipendenze amministrative e le prove pubbliche di identità necessarie al controllo dell'attestazione. Il codice di staging verifica l'archivio, crea una directory NTFS protetta e ricontrolla inventario, impronte e ACL prima e dopo la rinomina.

Su DSG‑Shared, la replica ha verificato la lettura del token ristretto e il rifiuto della scrittura, dell'eliminazione e delle modifiche ai permessi. Ha caricato le dipendenze del controllore dal nuovo percorso, respinto un archivio alterato e un destinatario già presente. L'entry point ha rifiutato il token ordinario.

Archivio `c83cd00f8da21f6a138c7695e6643214d91c76d323f601bcf0f7cd333216cd7a`. Restano il collaudo dell'avvio con un token amministrativo e le revisioni reali. Nessuna installazione di produzione, richiesta R4 o apertura di PixInsight.
