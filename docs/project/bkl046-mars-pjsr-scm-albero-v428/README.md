# BKL-046 — Verifica dell'albero bootstrap prima dell'abilitazione SCM

Il verificatore v428 rilegge l'albero del pacchetto v427 da disco usando le impronte del manifest e della configurazione fornite dal chiamante. Confronta gli 804 file con dimensioni e SHA-256, controlla il legame della configurazione con interprete, carico e policy e rilegge lo stato dell'albero dopo il calcolo degli hash.

Su DSG-Shared, una replica NTFS isolata ha superato la verifica completa. Sono stati respinti otto casi, inclusi file mancanti o alterati a parità di lunghezza, directory extra, alias di maiuscole e hardlink esterni. Al termine è stato riletto l'intero albero ripristinato.

L'adattatore amministrativo deve chiamare il verificatore sul payload protetto prima di impostare Demand. Deve garantire separatamente la protezione del contenitore e delle DACL e l'esclusione di scrittori concorrenti. La doppia scansione rileva variazioni osservabili durante la lettura. Non costituisce un blocco di sistema. Nessuna modifica al registro R4, avvio SCM o ammissione PixInsight.

