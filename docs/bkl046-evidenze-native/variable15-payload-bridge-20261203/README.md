# BKL-046 · Payload compatto per il bridge Variable15

Il payload conserva i campioni e i pesi Float32 in ordine esplicito, con identità della fixture, coordinate, elenco dei casi, build e SHA-256 dei parametri per caso. Il resoconto di parametri in chiaro e la diagnostica dei fallimenti restano sul percorso di custodia del chiamante. Il formato compatto accetta solo 72 casi osservati e rifiuta numeri non finiti o valori che cambierebbero passando a Float32.

Con i campioni simulati, il payload misura 185.163 byte e il frame SEAL 247.032 byte. Il collaudo ha usato il parser di trasporto già archiviato, SHA-256 e99fd16ff0438f4312f36cdfeb77d1501b297c62af2fc3a17ea188a4477886ba, e uno storage simulato. Ha verificato la sequenza OPEN, BEGIN, SEAL, il rifiuto del secondo sigillo e la decodifica nel comparatore dei 24 casi Square e 48 Variable15.

Per riprodurre usare una copia locale di collauda.cjs con codifica.js, ricevuta simulata, storage_wire.cjs e due output nuovi. Il loader Node sulla condivisione UNC ha respinto la ricerca di package.json, mentre la stessa copia locale ha completato il test. Per decodificare usare decodifica.py con il comparatore congelato, l’archivio Square, il file binario e un output nuovo.

Restano da collegare il provider PJSR, lo storage verificato sulla prenotazione corrente e la pubblicazione sotto supervisione. Nessun avvio PixInsight e nessuna attestazione di ammissione. [Raccolta dei campioni](../variable15-produttore-campioni-20261203/README.md)
