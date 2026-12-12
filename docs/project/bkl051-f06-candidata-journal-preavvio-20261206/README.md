# BKL-051 F06 · Candidata di revisione per il journal prima dell’avvio

La candidata integra il limite proposto del journal del processo padre. Il launcher verifica che i quattro file siano assenti prima di registrare il consumo del mandato e ripete la verifica immediatamente prima di creare il processo padre. Il trasporto verifica anche all’aggancio. Un file comparso dopo il consumo del mandato ferma l’avvio e lascia la ricevuta di consumo disponibile per la riconciliazione.

Il loader vincola i 24 componenti del launcher. Due file hanno nuove impronte e i 22 rimanenti coincidono con il manifesto operativo precedente. Il soggetto della candidata è `c567f013c18aac2f4cafff8ac0d836fb79631cd4b87820f6fcad637d045b4ba4`. Due esecuzioni hanno superato gli stessi 16 casi. Il test col loader rifiuta il soggetto storico. I test di avvio usano un coordinatore simulato e un confine di creazione del processo isolato. Verificano il rifiuto prima del consumo, il rifiuto di un file comparso in seguito e il percorso previsto a directory pulita.

Per replicare, comporre la directory `launcher` con i 22 componenti precedenti verificati contro il manifesto e i due sorgenti di questa candidata. Usare il manifesto candidato, il nuovo soggetto, `preavvio.test.cjs` e i tre test della [proposta di limite precedente](../bkl051-f06-proposta-limite-journal-20261206). Eseguire i quattro test con Node v24.22.3 su una copia NTFS locale. Il pacchetto completo rimane su K:.

Le revisioni ARB e RQ devono riferirsi al nuovo soggetto. Il limite operativo resta da qualificare con la traccia reale. L’avvio nativo rimane soggetto a camera presente, trust, preflight e ammissione R4.
