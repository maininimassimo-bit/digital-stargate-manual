# BKL-046 — verifica dei permessi DECam

Il verificatore distingue il fascicolo scientifico dalla precedente candidata Gaia. Lega le firme ARB e RQ, l’iscrizione di deployment e il grant operatore al soggetto esatto, comprese le impronte del launcher e del fascicolo. L’avvio e la chiusura richiedono emissione e consumo distinti. La chiusura ricontrolla ricevuta terminale, nonce, sessione, PID, HWND, FILETIME, hash dello screenshot e prenotazione R4. Il rilascio richiede una prova indipendente di uscita dello stesso processo.

Tredici scenari sono stati verificati con firme Ed25519 temporanee e il registro monouso NTFS su O:. Sono state respinte ripetizioni, difformità di revisione o fascicolo, modifica del frame o della ricevuta, perdita del vincolo R4 e uscita priva di prova.

Il verificatore è candidato. Le osservazioni del processo e della ricevuta sono simulate in questo test e devono essere collegate ai canali effettivi. Le firme di prova non costituiscono revisioni o autorizzazioni di produzione. Nessuna ammissione canonica o esecuzione PixInsight.
