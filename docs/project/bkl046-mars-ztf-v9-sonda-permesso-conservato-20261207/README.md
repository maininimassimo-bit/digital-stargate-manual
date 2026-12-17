# BKL-046 MARS ZTF v9 — Permesso firmato conservato

Il launcher conserva i byte del permesso operatore di rilascio dopo la verifica
della firma. Il verbale d'uscita registra l'impronta del pacchetto e il controllore
R4 verifica l'impronta e la richiesta prima del rilascio. Il permesso è
riconducibile alla prova d'uscita, che comprende gli hash della finestra,
dell'acquisizione e delle osservazioni. Il percorso di produzione richiede
questo artefatto.

La replica ha verificato la firma Ed25519 conservata anche dopo l'uscita
del processo padre. Una modifica del pacchetto dopo l'uscita ha mantenuto la
prenotazione in replica e il guardiano non ha emesso il rilascio.

Sono state usate chiavi di prova. Restano da qualificare la fiducia operatore
in Sessione 0 e l'uso del pacchetto nel piano scientifico successivo.
