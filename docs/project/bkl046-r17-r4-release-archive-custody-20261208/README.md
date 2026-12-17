# BKL-046 · Custodia dell'archivio durante il rilascio R4

Il custode candidato verifica operazione e prenotazione della prova consegnata dal padre originale. Calcola il percorso a partire dalla radice fissata per l'esecuzione, confronta le identità NTFS della directory e dei due file, e ricalcola le impronte dai file aperti. Mantiene gli handle durante la transizione del registro e l'emissione della conferma. La condivisione dei file aperti consente lettura e impedisce apertura in scrittura, eliminazione o sostituzione. L'handle alla directory impedisce la sua rinomina.

La replica usa l'owner Node con identità BKL-051, il provider candidato BKL-046, un padre Python testimone e il registro temporaneo del custode R18 R2. Il banco collega la prova dell'archivio alla risposta formale del testimone e attiva esplicitamente la radice protetta nel custode. Il percorso di produzione del CLI resta da collegare e revisionare con il launcher completo.

Il riscontro documenta sette casi. Rendiconto alterato a lunghezza invariata dopo l'uscita del padre, file a byte identici con nuova identità e prova con prenotazione diversa lasciano intatto il record attivo, senza ricevuta. I tentativi di mutazione e rinomina iniettati prima del commit sono respinti da NTFS e il caso integro viene rilasciato. La perdita della conferma dopo la transizione produce un esito incerto per il chiamante, con una ricevuta verificabile nel registro di replica e senza reinvio.

La protezione dimostrata copre gli oggetti custoditi durante il rilascio. Il banco non qualifica aggiunte concorrenti alla directory, handle di mapping preesistenti, persistenza dopo perdita di alimentazione, firme di produzione o esito scientifico. Nessun accesso al registro canonico, nessuna ammissione di produzione e nessun avvio PixInsight.

Riproduzione su DSG-Shared, da copia estratta, con Node del runtime Codex:

    node banco.cjs replica.json O:\dsg-shared-runtime-v3