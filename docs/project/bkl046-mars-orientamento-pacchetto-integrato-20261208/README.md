# BKL-046 · Pacchetto integrato della sonda MARS/ZTF

Il pacchetto congela i 56 membri utilizzati da controller, padre, osservatore e servizio. Python isolato ha verificato il manifesto, trattenuto i file e caricato il punto d'ingresso di tutti e quattro i ruoli. Un secondo assemblaggio ha riprodotto il manifesto e le impronte di tutti i membri.

L'integrazione ha evidenziato che l'osservatore usava l'endpoint della ricevuta mentre il programma PJSR richiede quello dell'ammissione in diretta. Il candidato ora deriva l'endpoint attraverso lo stesso costruttore usato dal padre. Il banco ha ricostruito la richiesta START con il vero binario installato, i due FITS congelati e un profilo isolato. Script e argomenti hanno dato le stesse impronte nei due percorsi. L'endpoint della ricevuta è stato respinto.

Il dossier qualifica il caricamento e la ricostruzione delle istruzioni con un'ammissione di prova. Restano il punto d'ingresso interattivo protetto, il collaudo combinato con l'emittente in Sessione 0 e le firme per il soggetto operativo. Nessuna lettura del registro canonico, ammissione di produzione o esecuzione PixInsight.
