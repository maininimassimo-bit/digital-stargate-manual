# BKL-046 MARS ZTF v9 — comando nativo firmato

Il padre scientifico può preparare il processo tramite NativeLaunch. L'eseguibile installato è vincolato al descrittore ed è custodito con un handle di lettura senza condivisione di scrittura o cancellazione. Il comando usa un vettore deterministico per il profilo e per lo script assemblato. Il permesso START_NATIVE autentica anche le impronte del vettore di argomenti e dello script, e lo slot effettivo PixInsight. Lo slot del descrittore indica il ruolo dell'operazione e resta distinto dallo slot dell'applicazione.

L'autorità verifica l'intera richiesta contro il comando custodito sia prima di accettare il permesso sia prima di consumarlo. La mutazione di una delle tre voci aggiunte o la perdita dell'ammissione impediscono il lancio. La custodia dell'eseguibile termina dopo una prova d'uscita collegata al processo originale, oppure al termine di una preparazione che non ha avviato alcun processo.

Il collaudo ha usato il binario reale da 82.432.472 byte, verificato con i lock Windows e un registro simulato. Le firme Ed25519 del test usavano chiavi effimere. La prova non avvia PixInsight e non richiede ammissione. Restano il collegamento operativo all'autorità firmata, la chiusura nativa con il riscontro terminale e la revisione del pacchetto completo.
