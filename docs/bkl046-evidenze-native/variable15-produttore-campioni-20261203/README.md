# BKL-046 · Modulo di raccolta dei campioni CFA

Il modulo riceve dal chiamante il piano con la fixture verificata, l’impronta del legame assoluto e le funzioni del runtime ospitante. Controlla la matrice dei 72 casi e i nomi dei sidecar, imposta esplicitamente le opzioni congelate per la build 1719 e struttura i campioni per il comparatore numerico. Verifica gli identificativi delle finestre prima della lettura e chiude soltanto le finestre riconosciute come uscite della singola operazione. In caso di errore conserva l’esito e marca le operazioni rimanenti come non eseguite.

Il collaudo Node ha prodotto 72 risultati simulati e verificato la chiusura di 144 finestre create dalla simulazione, preservando la finestra estranea. Otto casi negativi sono stati respinti, inclusi identificativo estraneo, geometria difforme, campione non finito, mancata chiusura, fallimento del processo, legame difforme, duplicato e build storica. Il comparatore Python ha accettato i 24 casi Square e i 48 casi Variable15 simulati.

Il modulo è privo di punto d’ingresso. Il chiamante nativo deve verificare i file e la custodia della prenotazione, fornire le API reali e persistere esito e diagnostica. Rimangono da esaminare la compatibilità PJSR, l’integrazione col supervisore e le revisioni prima dell’ammissione R4. Nessuna prova PixInsight è stata eseguita.

Per riprodurre usare collauda.cjs con il modulo, casi.json, predictions.json estratto dall’archivio Square e due nuovi output. Il primo output entra nel comparatore numerico tramite --receipt. [Controllo dei risultati](../variable15-verifica-ricevuta-20261203/README.md)
