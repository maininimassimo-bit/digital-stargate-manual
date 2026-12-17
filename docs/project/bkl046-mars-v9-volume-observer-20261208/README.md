# DSG-Shared · Osservazione dello spazio per MARS v9

Il profilo salvato di PixInsight 1.9.6 usa lo spazio temporaneo di Windows su C: per i file di swap. Sul profilo DSGSetup era salvato soltanto lo slot 001. La candidata MARS usa un nuovo slot maggiore di uno. La posizione effettiva dei suoi temporanei va rilevata durante il tentativo; la preferenza dello slot 001 e l'ambiente della shell non la dimostrano. PixInsight documenta che la cronologia delle immagini usa spazio su disco. [Documentazione PixInsight](https://pixinsight.com/astrophotocl/outreach/pixinsight_eccai_2006.pdf#page=19)

L'osservatore apre soltanto un handle di interrogazione e attesa sul processo già avviato. Verifica PID, FILETIME di creazione e percorso dell'eseguibile. Registra il minimo campionato dello spazio disponibile su ciascun volume indicato e la variazione cumulativa del contatore Windows di scrittura del processo. Il minimo del volume include gli altri processi e fra due campioni possono esserci picchi non rilevati. Il contatore del processo non attribuisce i byte a un volume o a uno specifico file. Alla scadenza l'osservatore restituisce lo stato raccolto lasciando il processo in esecuzione. La misura inizia dopo l'associazione all'identità e può perdere l'attività di avvio precedente.

Il collaudo con un processo testimone ha scritto e sincronizzato 8 MiB su C: e 8 MiB su O:. L'osservatore ha rilevato l'attività di entrambi i volumi e l'uscita del testimone, ha respinto FILETIME o immagine difformi e ha lasciato il processo attivo al timeout. Il banco ha rimosso le proprie cartelle. L'uso sul tentativo MARS richiede gli identificativi della prova ammessa, ottenuti dalla custodia già in uso, e va sottoposto alla normale revisione se integrato nel launcher. Non è stato osservato un picco reale PixInsight.

Ripetere il collaudo su DSG-Shared con Python e un percorso di uscita assente.

    python -I -S -B collauda.py replica.json
