# BKL-046 MARS/ZTF v9 — controllore R4

Il controllore richiede un preflight riuscito e la decisione ACQUIRE prima di contattare R4. Attende LEASE_READY e solo allora crea il processo padre scientifico. Deriva PID, FILETIME e sessione dal suo handle e invia BIND_ORIGINAL. Il padre apre indipendentemente i record R4, confronta l'identità della directory e del guardiano e accetta il contesto solo se identifica sé stesso. Il controllore rilegge l'uscita e la prova custodita prima di inviare RELEASE al guardiano. Gli errori seguono il percorso di chiusura del canale senza inviare segnali al padre o a PixInsight.

Il collaudo ha usato il codice R4 installato, processi e handle reali e un registro isolato. Il caso nominale ha prodotto una ricevuta verificata. Un hash della prova errato, l'uscita non zero del padre o un processo ancora segnalato hanno trattenuto la prenotazione. Il rifiuto del preflight ha impedito anche il consumo di ACQUIRE. I dati scientifici e la prova di chiusura erano sintetici.

Resta il collegamento dell'entrata del padre ai runtime di firma e osservazione con i token di produzione. Il registro canonico e PixInsight restano fuori dal collaudo.
