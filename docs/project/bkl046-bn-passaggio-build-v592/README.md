# BKL-046 · Matrice di verifica delle soglie BackgroundNeutralization v592

Il manuale installato in DSG‑Shared ha un'impronta diversa da quella del documento associato ai test storici sulla build 1706. La descrizione corrente esclude l'uguaglianza alla soglia inferiore e implica che l'uguaglianza alla soglia superiore sia inclusa. Il caso grigio storico con valore 0,25 e soglia superiore 0,25 resta in disaccordo con la seconda interpretazione.

La matrice fissa 24 casi con riferimenti grigi e RGB, campioni a 32 e 64 bit, valori binari esatti e sei configurazioni di soglia. Otto casi distinguono le previsioni con limite superiore incluso da quelle con due limiti stretti, assumendo una risposta zero per i canali senza campioni eleggibili. Il test futuro deve registrare i valori effettivi dei parametri e misurare il fondo additivo implicito dai pixel riletti.

Sono fissate le impronte del manuale, dell'eseguibile, del modulo ColorCalibration e del relativo file di firma. La build 1719 è il bersaglio da confermare nel processo nativo. Il controllo ha letto solo i file installati. La matrice resta da eseguire dopo revisione indipendente del codice di prova e ammissione R4. Nessuna evidenza nativa nuova o chiusura scientifica è attribuita a questo dossier.
