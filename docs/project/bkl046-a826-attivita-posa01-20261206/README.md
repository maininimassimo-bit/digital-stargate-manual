# BKL-046 — attività della prima posa A826

Sette campioni su 57,53 secondi identificano lo stesso processo QEMU per PID e istante di creazione. Durante il campionamento i contatori del processo sono aumentati di 440.114.688 byte in lettura e 1.561.342.464 in scrittura, con 67,28 secondi CPU. La lunghezza logica del disco di lavoro è aumentata di 1.113.821.184 byte. L'ora di ultima scrittura dello swap è cambiata. Il disco dei risultati non ha mostrato una variazione di questa ora nella finestra osservata.

I contatori Windows comprendono le operazioni complessive del processo. Le informazioni del filesystem descrivono i file del guest dall'esterno. Nessun dispositivo del guest o immagine aperta è stato letto. Dai campioni si può confermare attività effettiva, mentre la fase esatta e il tempo residuo rimangono indeterminati.

Il lettore della telemetria Linux lavora solo su un risultato sigillato dal verificatore dei 24 IFU. Il collaudo con dati di prova verifica il campione terminale incompleto, il rifiuto di tempi incoerenti e di usi dello swap oltre il limite, e la lettura coerente dei contatori. Le misure Linux effettive restano in attesa dell'archiviazione della posa.
