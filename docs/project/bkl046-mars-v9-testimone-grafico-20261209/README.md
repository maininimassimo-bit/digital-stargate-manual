# BKL‑046 · Acquisizione e chiusura MARS v9 con finestra testimone

Su DSG-Shared, il controller candidato ha usato il guardiano R4 e un registro NTFS isolato. Il processo padre ha aperto una finestra testimone WinForms, ha verificato l'istanza e l'ha legata alla prenotazione e alla richiesta. Il codice MARS ha acquisito la finestra effettiva con `PrintWindow`, ha verificato il PNG, ha inviato `WM_CLOSE` solo alla finestra associata e ha verificato l'uscita a zero dallo stesso handle di processo.

Il controller ha riletto le evidenze e il guardiano ha emesso la ricevuta di rilascio della prenotazione di prova. Il rapporto conferma anche l'assenza del record attivo nella replica. L'acquisizione grafica, la chiusura e il rilascio sono reali entro il banco di prova. Le osservazioni astronomiche e il permesso operatore sono simulati. Non sono state misurate variazioni di focus o cursore.

Il risultato qualifica il percorso grafico sul testimone. Restano da verificare la firma operativa, il comportamento della finestra PixInsight e le osservazioni astronomiche ammesse da R4. Nessuna risorsa canonica modificata.
