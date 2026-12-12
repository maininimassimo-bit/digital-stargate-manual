# BKL-046 — Verifica indipendente dei campioni XISF v606

Il lettore confronta bit per bit i tre canali RGB di un singolo XISF 8×8 con i campioni registrati dopo la riapertura. Controlla geometria, formato Float32 o Float64, dimensioni dichiarate, intervallo dei campioni e checksum XISF se presente. Legge una copia privata dei byte verificati, usando il decoder indipendente xisf 1.0.1.

Il collaudo ha confrontato 24 XISF sintetici completi. Ha coperto blocchi senza compressione, zlib, LZ4, LZ4HC e Zstandard. Ha respinto 24 variazioni di un ULP in file validi e un blocco con checksum alterato. La specifica XISF è stata consultata dalla copia installata di PixInsight, la cui impronta è nel riscontro. Il test non ha avviato PixInsight e non contiene acquisizioni native.

Il manifest pacchetti registra le impronte delle dipendenze conservate su H:. Per riprodurre il test su CPython 3.12 x64 Windows, installare le tre wheel verificate in una directory runtime isolata con pip --no-index --no-deps --target. Dal sorgente xisf verificato estrarre src/xisf.py in runtime e PKG-INFO come runtime/xisf-1.0.1.dist-info/METADATA. Eseguire verifica-xisf.py con il JSON fixture strict v594, la cartella contenente runtime e la specifica locale XISF nel percorso documentazione di PixInsight. La cartella fixtures deve essere assente alla partenza.
