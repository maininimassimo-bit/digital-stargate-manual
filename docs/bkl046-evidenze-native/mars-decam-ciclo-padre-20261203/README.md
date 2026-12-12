# BKL-046 — ciclo del processo padre DECam

Il ciclo compone il vincolo al tentativo, il launcher monouso e il collegamento al supervisore DECam. Predispone l’ascolto della pipe prima di chiedere il permesso di avvio, vincola il peer al processo effettivamente creato e mantiene la custodia dei file fino all’uscita osservata. L’uscita e il rilascio del registro R4 rimangono operazioni distinte.

Tre casi offline su DSG-Shared hanno superato la verifica con il renderer candidato, una pipe Win32 e un processo testimone Qt. Il caso nominale ha verificato il PID del peer. Una perdita dell’ammissione simulata dopo il consumo ha impedito la creazione del processo. Un rifiuto simulato del supervisore ha mantenuto la custodia dello startup fino all’uscita del testimone. I nuovi tentativi sono stati respinti.

Il test usa una decisione R4 simulata e un sostituto del supervisore scientifico. Non ha avviato PixInsight né modificato la prenotazione del registro canonico. Restano da verificare il flusso con il supervisore effettivo, la chiusura qualificata e la disposizione finale del registro.
