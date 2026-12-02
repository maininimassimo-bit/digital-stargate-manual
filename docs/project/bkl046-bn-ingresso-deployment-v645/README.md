# BKL-046 — Verifica dell'ingresso di deployment

Il modulo riceve dal canale di deployment autenticato l'impronta attesa del descrittore. Verifica che il descrittore corrisponda alla macchina, all'avvio, alla sessione e alle impronte effettive di piano, matrice, launcher, Node, Python, PixInsight e osservatore. Rilegge le due revisioni e l'ancoraggio, verifica che il firmatario dell'operatore corrisponda alla chiave pubblica attestata e collega la risposta del peer al deployment. Una richiesta deve scadere entro la validità del deployment.

Il banco legge le impronte effettive su DSG-Shared e usa chiavi effimere e risposte simulate del peer. Il caso integro è passato e il suo riuso è stato respinto. Dodici casi negativi hanno bloccato l'ingresso prima di contattare il peer, inclusi descrittore errato, alterazione di launcher e osservatore, sessione diversa, chiave operatore inattesa e scadenza.

L'ingresso è candidato e resta da collegare a un'installazione autenticata su DSG-Shared e al launcher definitivo. Il preflight canonico ha confermato la prenotazione MARS trattenuta e l'assenza dell'autorità di produzione. Nessuna ammissione richiesta e nessun avvio PixInsight.

[Riscontro](riscontro.json) · [Ingresso di deployment](deployment.cjs) · [Collaudo](collauda.cjs)
