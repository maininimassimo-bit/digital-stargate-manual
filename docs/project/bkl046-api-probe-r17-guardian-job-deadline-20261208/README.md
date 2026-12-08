# BKL-046 · R17-01 · Scadenza osservata dal titolare del Job Object

Il banco estende il custode R18 R2 in replica con un timer monotono ancorato al trasferimento BIND_ORIGINAL. Il timer viene osservato da un thread del custode indipendente dal canale di comando e dal processo testimone. Alla scadenza marca la revoca prima di chiudere il Job Object. Il padre verifica il limite prima della ripresa e il custode rifiuta il rilascio del padre originale quando l'esecuzione risulta scaduta.

| Caso | Ripresa | Effetto | Risposta a RELEASE |
| --- | --- | --- | --- |
| Completamento in tempo | Sì | Presente | LEASE_RELEASED |
| Scadenza con copia temporanea dell'handle ancora nel padre | No | Assente | Prenotazione trattenuta |
| Scadenza dopo la chiusura dell'handle temporaneo, testimone sospeso | No | Assente | Prenotazione trattenuta |
| Scadenza con testimone ripreso, ancora in attesa | Sì | Assente | Prenotazione trattenuta |

Nei tre casi scaduti il testimone e il padre sono usciti con codice zero. Il custode ha respinto l'unica richiesta di rilascio, non ha scritto la ricevuta e ha conservato i tre record originali. Le nove richieste concorrenti BKL-046, BKL-049 e BKL-051 sono state respinte. Il testimone conserva l'handle originale fino alla rilettura dell'uscita. Il controllo a tempo si svolge su una prenotazione NTFS isolata e usa un testimone, non il processo PixInsight.

Il riscontro misura il ritardo osservato tra scadenza e chiusura dell'handle del custode. Il valore dipende dallo scheduling e la soglia del banco è un criterio di test, non una garanzia per il runtime di produzione. Se la copia temporanea è ancora aperta, il job termina il testimone quando anche quella copia viene chiusa; il banco osserva il figlio ancora sospeso in quel punto. Rimangono da fissare l'origine e il budget nel piano operativo, qualificare il comportamento sotto carico e integrare il controllo mantenendo le verifiche di R4, PJSR e chiusura grafica. Registro canonico e PixInsight fuori dalla prova.

Ripetere da archivio estratto con Python su DSG-Shared, verso un nome di riscontro assente:

    python -I -S -B collauda.py replica.json O:\dsg-shared-runtime-v3

Gli esiti devono coincidere. I campioni di latenza sono misure di ciascuna esecuzione e possono differire.
