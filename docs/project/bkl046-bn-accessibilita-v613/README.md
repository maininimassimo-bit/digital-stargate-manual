# BKL-046 — Supervisore del terminale con accessibilità osservata v613

Il supervisore integra il parser delle rappresentazioni UIA v612. Calcola le impronte sul frame e sull'albero originali e verifica che la revisione riguardi proprio quella finestra. Richiede un unico terminale concorde e ripete la verifica dell'identità Windows dopo l'osservazione.

Il collaudo ha riprodotto il frame e l'albero originali della finestra WinForms v612. Il provider e la revisione sono stati riprodotti nel banco. Sono stati respinti duplicazione, controllo inatteso, cambio PID, testo della revisione diverso, mutazione dell'osservazione e finestra di dialogo attiva. PixInsight è rimasto chiuso.
