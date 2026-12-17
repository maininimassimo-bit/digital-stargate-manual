# BKL-051 F06 · Rilettura dei fronti Trigger Out

Il verificatore legge entrambi gli export proposti del registratore prima della correzione dei fronti. Confronta le impronte dichiarate con i byte letti e richiede un riferimento di configurazione fornito separatamente. Per ogni sessione confronta sorgente, contatore, frequenza, polarità, ancore e tutti i 144 record ordinati. Collega ogni coppia di fronti allo slot, alla connessione e al nome e all'impronta XISF dichiarati. Rilegge gli ingressi dopo il calcolo e applica il verificatore temporale già fissato per SHA-256.

Due repliche sintetiche hanno prodotto lo stesso rapporto su 288 eventi. Sono state respinte sette varianti di export. Sei avevano un'impronta aggiornata e contenevano un fronte, un'impronta immagine, un'ancora o una configurazione diversa, un record mancante o un'inversione di ordine. Il banco ha ripetuto anche i dieci casi negativi del controllo temporale.

Il formato del registratore è una proposta per la revisione. Restano da qualificare la conversione dal formato fisico e la provenienza dell'export. Le impronte XISF in questo controllo sono dichiarate. L'autenticazione e la verifica dei file XISF originali e l'ammissione R4 restano ingressi operativi distinti. Nessun avvio di PixInsight.
