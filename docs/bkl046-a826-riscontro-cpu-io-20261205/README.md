# BKL-046 · Riscontro CPU e I/O del calcolo A826

Il campione di 20,357 s ha vincolato il PID e l'orario di avvio alla ricevuta del guest. Il processo ha consumato 40,984 s CPU complessivi, con 20,109 s sul thread più attivo. I contatori del processo mostrano 0 byte letti e 253.952 byte scritti nel campione. Il log seriale conteneva il marcatore di avvio della ricetta, era invariato durante il campione e non conteneva un marcatore terminale.

Il log storico A826 riporta 436 s con la pipeline MUSE 1.6.1. Il guest in corso usa MUSE 2.8.7. Il campione dimostra attività CPU dell'emulatore nel periodo osservato. Lo stadio interno della ricetta e il tempo residuo non sono verificabili con questi contatori. Il guest è stato lasciato in esecuzione e i lettori a valle continuano a richiedere il risultato terminale.

Il campionatore riceve la ricevuta di avvio, il log seriale e un nuovo percorso di output. La lettura non modifica il guest o i dati scientifici.
