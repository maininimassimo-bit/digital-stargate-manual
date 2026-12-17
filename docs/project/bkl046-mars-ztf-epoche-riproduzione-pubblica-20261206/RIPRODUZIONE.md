# Riproduzione delle epoche ZTF BKL-046

Usare Python 3.12.14, NumPy 2.3.5, Astropy 7.2.0 e SciPy 1.16.3. Impostare OPENBLAS_NUM_THREADS=1. Il comando python -B riproduci.py - RISCONTRO.json usa l'API REST pubblica di GitHub, senza autenticazione. Al posto del primo trattino è possibile passare il percorso di GitHub CLI. Il file di riscontro deve essere nuovo.

Lo script verifica undici blob del commit a63a23b54fa2836d61cd9a687875e6117415059b e verifica dimensioni, intestazioni FITS e SHA-256 dei sedici ingressi pubblici. Usare --download-cache CARTELLA per conservare i download verificati tra tentativi. Iniziare con una cartella nuova. I ritagli IRSA supportano un ordine arbitrario dei parametri. Per il ritaglio Orion del 12 novembre 2018, l'ordine size, center, gzip ha restituito il FITS esatto dopo i 503 sugli altri tentativi. [Documentazione del servizio IRSA](https://irsa.ipac.caltech.edu/ibe/cutouts.html)

La prova ha scaricato tutti i sedici FITS da IRSA e li ha riletti dalla cartella temporanea di acquisizione. Riscontro e inventario sono in riscontro.json e acquisizioni.json. Il ricalcolo ha riprodotto esattamente ripetibilità stellare, rapporto completo del fondo (impronta pubblicata), sintesi del fondo e iniezioni dei gradienti. Il percorso opzionale --verified-archive RADICE ha riprodotto gli stessi rapporti usando copie d'archivio verificate, come documentato separatamente in riscontro-archivio.json.

L'elenco stellare minimo fissa l'ingresso della misura. Restano fuori dalla riproduzione la selezione iniziale dal catalogo completo, l'elaborazione nativa PixInsight, MARS e la definizione di soglie di approvazione.
