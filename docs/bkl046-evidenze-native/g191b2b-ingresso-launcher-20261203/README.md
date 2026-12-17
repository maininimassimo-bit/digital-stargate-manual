# BKL-046 · Ingresso del launcher G191B2B

Il renderer dei collaudi usava un soggetto sintetico. La specializzazione ora rilegge direttamente il manifest di revisione congelato e verifica dimensione e SHA-256 dei dodici moduli da quel manifest. L'ingresso verifica deployment, operazione, ricevuta LEASE_READY e processo custode. Esige che active e acquired coincidano e che non esistano ancora un record originale o un rilascio. Il digest della richiesta comprende operazione, richiesta, prenotazione, soggetto, PID del custode e impronta di active.

Il controllo rilegge l'eseguibile PixInsight installato e i tre file del renderer, verifica gli argomenti per una nuova istanza, vincola chiave pubblica e runtime Node e rifiuta ticket o claim anticipati. Prima di restituire gli argomenti ricontrolla il custode, i record e la scadenza. La funzione restituisce la configurazione verificata senza avviare processi.

Le due esecuzioni hanno accettato il caso esatto e respinto dodici casi difformi. Il custode e le firme di produzione sono emulati. La verifica dell'eseguibile usa il file effettivo installato sulla VM. Servono ancora l'integrazione con il custode canonico e l'ancoraggio autentico. Nessuna ammissione o esecuzione PixInsight.

Per riprodurre, passare a genera.py il renderer G191B2B, startup-check.cjs CAL-9560 e uno staging vuoto. Aggiungere ingresso.cjs e deployment.cjs. Eseguire collauda.cjs con lo staging, la cartella dei moduli renderer, review-subject.json e una nuova directory di lavoro sulla VM con il binario PixInsight previsto. [Pacchetto di revisione](../g191b2b-revisione-20261203/README.md)
