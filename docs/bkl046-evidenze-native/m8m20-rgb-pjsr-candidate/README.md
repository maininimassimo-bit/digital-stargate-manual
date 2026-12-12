# BKL-046 — Adattatore PJSR della fixture RGB M8/M20

I sei piani Bayer vengono divisi per 65.535 per rappresentarli in Float32 normalizzato. L’adattatore fissato in v783 apre ogni piano e il verificatore confronta l’impronta dopo la rilettura tramite Image.toFloat32Array. Ricalcola quindi il piano di codici interi, verifica l’impronta del ritaglio originale e confronta i conteggi RGB con il manifest.

Il test con oggetti PJSR emulati ha verificato la ricostruzione esatta di 24.576 codici campione e 18 gruppi di conteggi. Ha respinto build diversa, lettura corta e rilettura alterata. Se la liberazione dell’immagine fallisce, conserva l’oggetto e l’errore iniziale insieme all’errore di pulizia.

Per riprodurre, estrarre input.zip in una cartella nuova. Concatenare adattatore.js del renderer v783, rgb-evaluator.js della fixture RGB, verify-rgb.js e test-tail.cjs. Eseguire il file con Node 24, passando la directory estratta. normalize.py ricrea input.zip prendendo la radice della fixture RGB e una destinazione nuova.

Il collaudo emula Image e File. Il percorso PJSR effettivo, il trasporto integrato e il comportamento della normalizzazione in PixInsight richiedono ancora una prova ammessa.
