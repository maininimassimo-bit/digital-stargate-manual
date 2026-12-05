# Riproduzione delle epoche ZTF BKL-046

Usare Python 3.12.14, NumPy 2.3.5, Astropy 7.2.0, SciPy 1.16.3 e GitHub CLI. Impostare OPENBLAS_NUM_THREADS=1. Il comando è python -B riproduci.py GH RISCONTRO.json, con GH impostato al percorso dell'eseguibile gh. Il file di riscontro deve essere nuovo.

Lo script verifica undici blob Git del commit a63a23b54fa2836d61cd9a687875e6117415059b e le dimensioni, le intestazioni FITS e lo SHA-256 di sedici ingressi pubblici. Per usare copie d'archivio già disponibili aggiungere --verified-archive RADICE, con i percorsi relativi definiti dallo script. In questa modalità il riscontro identifica espressamente la provenienza locale.

La riproduzione con le copie verificate ha ricalcolato esattamente ripetibilità stellare, rapporto completo del fondo (impronta pubblicata), sintesi del fondo e iniezioni dei gradienti. Il nuovo download completo da IRSA è ancora da verificare. Il tentativo ha ricevuto HTTP 503 per il FITS scientifico di riferimento M20 dopo i tentativi previsti.

L'elenco stellare minimo fissa l'ingresso della misura. Restano fuori dalla riproduzione la selezione iniziale dal catalogo completo, l'elaborazione nativa PixInsight, MARS e la definizione di soglie di approvazione.
