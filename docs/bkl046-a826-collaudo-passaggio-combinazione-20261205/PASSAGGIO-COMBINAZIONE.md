# BKL-046 · Collaudo del passaggio alle combinazioni A826

Il monitor Windows attende quattro confronti scipost leggibili e verifica le ricevute delle quattro pose prima di passare alle combinazioni. Il collaudo ha usato il monitor con impronta congelata, una replica in directory temporanee e sostituti per i programmi a valle. L'intervallo di attesa è stato accorciato per eseguire i casi negativi.

Il caso positivo ha chiamato nell'ordine il legame delle quattro pose, la preparazione del trasferimento, la creazione della ISO, il lanciatore, la rilettura e l'attribuzione OH. Ricevuta alterata, contatore di esaurimento memoria, confronto incompleto e confronto assente hanno impedito qualsiasi passaggio a valle. Due repliche hanno prodotto rapporti byte-identici.

Il collaudo non ha avviato QEMU o modificato le ricevute reali. La prova scientifica richiede ancora l'output verificato del cielo, le quattro pose scipost e la rilettura dei cinque cubi. Il test Python riceve il percorso di un nuovo rapporto e usa PowerShell 7.
