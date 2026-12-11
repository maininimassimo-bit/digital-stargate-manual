# BKL‑046 · Correzione del controller di orientamento MARS/ZTF

Nel controller V2 precedente mancava l'importazione di `sha256`. Il replay ha riprodotto il `NameError` dopo l'associazione del processo padre, al momento di calcolare le impronte dei tre record R4. Con la correzione, lo stesso percorso con guardiano reale e un processo Python testimone ha raggiunto il punto di rilascio previsto. Il test intercetta quel punto e lascia la prenotazione della replica trattenuta, così il rilascio del prodotto non viene simulato come riuscito.

Il preflight verifica anche la corrispondenza dei file ARB e RQ con `CURRENT.json`, del soggetto comune col soggetto F06 e di `RegistryIdentity` con la policy attesa. Il collaudo ha respinto una policy alterata, una policy coerente nell'impronta ma riferita al `CURRENT.json` sbagliato, un soggetto comune alterato e una ricevuta RQ alterata. Il caricatore ha verificato il nuovo manifesto da 59 membri.

I due moduli sostituiscono gli omonimi sotto `probe/` nella candidata V2. La prova usa una replica locale, un valore di registro di prova e autorizzazioni simulate. Il candidato aggiornato richiede revisione sui byte definitivi. Nessun servizio MARS o PixInsight è stato avviato e il gate canonico è rimasto intatto.
