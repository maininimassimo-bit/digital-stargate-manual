# BKL-046 · Autorità R4 per il trasporto Drizzle

Il collaudo usa il coordinatore R4 installato con un registro separato su O. Un processo Node reale ottiene un'associazione al registro. L'endpoint di scrittura interroga l'osservatore Python su una pipe separata. Per ogni richiesta l'osservatore verifica gli handle Windows del figlio originale, del padre e del coordinatore, poi rilegge record attivo, acquisito e originale prima di confermare la stessa generazione.

Nel caso valido il processo ha scritto e riletto un piano sintetico e il coordinatore ha rilasciato la prenotazione dopo l'uscita a zero. Un FILETIME difforme ha impedito di aprire l'autorità. Una modifica intenzionale alla copia isolata della ricevuta, dopo il salvataggio delle sentinelle, ha impedito la creazione del piano. Il coordinatore ha trattenuto entrambe le prenotazioni fallite.

Il test esercita la verifica continua dell'autorità con processi reali. Per il percorso nativo resta da legare l'identità di PixInsight e la parentela del suo helper al medesimo supervisore e al descrittore revisionato. Il collaudo non ha aperto PixInsight e non ha acceduto al registro canonico.
