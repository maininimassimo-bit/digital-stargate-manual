# API-probe R4 · Innesto consolidato e prepare del padre originale

La composizione iniziale congelava due moduli Python aggiuntivi. Sul vero padre della replica il controllo delle sorgenti ha restituito BOUNDED_SOURCE_ROWS prima di prepare. Il compositore consolidato mantiene 30 moduli Python e inserisce la verifica del permesso nel builder già presente e la pubblicazione nella factory già presente. Il limite di 64 sorgenti, il loader e il piano scientifico conservano i vincoli originari.

Il banco di ciclo esegue i metodi prepare_once e start_once originali con gli stessi componenti del permesso consolidato, un figlio innocuo, publisher NTFS reale e verificatori di prova. Il caso valido raggiunge RUNNING. Impronta difforme, rifiuto dell'ammissione e perdita del custode durante la pubblicazione finiscono in HOLD con lo stesso figlio trattenuto e nessun permesso finale.

Il banco integrato seleziona entrambi i descrittori con ricevute effimere. Il bootstrap e il padre originali preparano la replica NTFS e il banco controlla le sorgenti comuni, i tre record, i rifiuti di accesso in scrittura, la presenza del controllo nel JavaScript generato e l'assenza del permesso in PREPARED. Non viene inviato start. Il wrapper impedisce la creazione di processi nel padre del banco.

Questo pacchetto è la correzione della precedente composizione di prova a 32 moduli. Restano da verificare il launcher integrato oltre PREPARED, il runtime PJSR, i tempi operativi e le revisioni sui dati di produzione. Nessuna installazione, richiesta canonica o esecuzione PixInsight.

Ripetere su DSG-Shared con gli ingressi fissati dal compositore. Il percorso logico temporaneo della candidata deve essere assente.

    node collauda.cjs
    python -I -S -B collauda-ciclo.py O:\dsg-shared-runtime-v3 replica-ciclo.json
