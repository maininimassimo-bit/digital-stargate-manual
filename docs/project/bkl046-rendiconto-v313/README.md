# BKL-046 · Rendiconto v313

L'addendum registra la sensibilità del confronto affine/scalare alla composizione temporale di M20. Tutte le omissioni valgono contemporaneamente per le quattro partizioni e le due strategie. Sono verificate cinque omissioni singole e dieci doppie. I conteggi per modello e metrica aggiornano l'evidenza di PSF_PIXEL/3. Restano aperti 25 assi scientifici in sette famiglie e 19 criteri Owner.

La verifica scarica le tre fonti dai commit indicati in fonti.json e riproduce byte per byte il rapporto delle omissioni prima di aggiornare il rendiconto. Due ricostruzioni hanno prodotto gli stessi JSON. Per riprodurre da GitHub, salvare le tre fonti come fonti/<chiave>.json. Dal percorso del rapporto omissioni allo stesso commit recuperare ometti.py e fonti.json in riproduzione, con le due fonti a loro volta indicate come riproduzione/fonti/<chiave>.json. L'archivio H/K contiene già questo albero. Eseguire python -I -S -B consolida.py <radice> <destinazione-nuova>.

L'omissione rimuove coppie già misurate dagli aggregati, senza richiedere nuove acquisizioni. Lascia aperta la verifica su campi e visite indipendenti e il confronto PixInsight nativo.