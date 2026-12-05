# BKL-046 · Compatibilità LSF nella ricetta del cielo A826

EsoRex 3.13.6 con MUSE 2.8.7 ha eseguito muse_create_sky su due tabelle calibrate della posa cielo reale A826, IFU 23 e 24, tra 6535 e 6605 Å. Il guest ha verificato l'hash del plugin installato rispetto al pacchetto Debian già ispezionato. Il log registra il caricamento del candidato LSF come tabella accorpata dei parametri per slice. Lo stesso percorso di caricamento compare nel log ESO storico.

La ricetta ha restituito codice zero e scritto cinque FITS. La rilettura ha verificato gli SHA-256, una maschera di 314 × 29 pixel e uno spettro di 225 punti. Il fit del cielo ha restituito il codice CPL 21 per mancata convergenza. Il log storico, relativo ai 24 canali e alla banda integrale, registra la convergenza esplicita. Il pilota prova il caricamento LSF e l'esecuzione del flusso. Il modello risultante resta un artefatto diagnostico.

Lo script del tentativo completo salva lo stato del fit accanto ai prodotti e lo riporta nella console del guest. Il confronto dei log verifica sia il risultato positivo storico sia il risultato negativo del pilota. Il tentativo completo deve usare tutti gli ingressi verificati e dovrà attestare la convergenza prima del confronto scientifico e dell'uso del modello a valle.

[Preparazione del SOF del cielo](../bkl046-30dor-a826-sof-cielo-20261205/README.md)
