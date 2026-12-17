# BKL-046 Drizzle. Ispettore Windows indipendente

L'ispettore apre un handle del processo con permessi di interrogazione e sincronizzazione. Rilegge PID, FILETIME di creazione, sessione, thread e HWND, verifica l'unicità della finestra visibile e ricontrolla il processo e la finestra prima di restituire l'osservazione. Confronta il percorso dell'immagine associata al processo e l'impronta del file eseguibile su disco.

Su DSG-Shared, nella sessione interattiva 2, due collaudi hanno confrontato l'osservazione indipendente con gli identificativi dichiarati dalla finestra testimone. In entrambi i collaudi sono stati respinti una generazione diversa, una sessione diversa, un'impronta eseguibile errata e il processo dopo l'uscita. Il testimone si è chiuso normalmente.

Il controllo è di sola lettura. Non contiene operazioni di cattura o chiusura e non interroga il registro R4. La verifica del file su disco integra la custodia del processo originale prevista dal processo padre. Resta da collegare l'osservazione alla ricevuta e al contesto di prenotazione letti dalla directory della prova.

Per ripetere il collaudo, avviare `test.py` con il Python della VM dalla sessione interattiva, usando `-I -B -S`. Il test riusa la candidata v7 e il testimone fissati per impronta. PixInsight rimane chiuso.
