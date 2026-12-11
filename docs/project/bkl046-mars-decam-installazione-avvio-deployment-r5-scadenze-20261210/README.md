# Installazione e avvio del firmatario DECam R5

L'installatore in replica usa il runtime `64610d62e7f528e80e2cbe9b9b3ed87eb04762b80f80a67781b72633d22550d6`. L'avvio amministrativo verifica il manifest e le impronte di tutti i file installati sotto il blocco di attivazione prima di caricare il dispatcher e leggere l'attestazione.

Su DSG‑Shared, la replica ha verificato 33 file e i diritti NTFS dei compartimenti del firmatario. L'avvio ha accettato il runtime corrente e respinto sia il dispatcher storico sia una copia alterata. Il lock Win32 e il journal NTFS erano reali. Il collaudo ha simulato le transizioni del servizio, compreso il ripristino dopo ottenimento della risposta e la conservazione del journal in caso di esito incerto. Lo stato SCM è stato solo letto.

L'integrazione con il controllore amministrativo e le revisioni del pacchetto completo restano da eseguire. Il servizio di produzione è rimasto fermo. Nessuna richiesta di ammissione R4 e nessun avvio di PixInsight.
