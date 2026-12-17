# BKL-051 — verifica del binding F06 contro il coordinatore installato

La candidata F06, soggetto 98750a03d7b83b721edce3f0c588e9c4e8b37ae5f868a14b860ee1128139d759, è coerente nella replica. Node controlla tutti i 22 file del launcher e otto file del coordinamento nella replica. Il runtime Python con l'impronta prevista rilegge 125 moduli del soggetto e riproduce il bind PREPARE simulato. Il test Node è stato eseguito due volte con esito identico.

Sul registro canonico a K:, il verificatore reale rifiuta i byte di CURRENT.json con COORDINATION_SOURCE_CHANGED:CURRENT.json. Differiscono anche MANIFEST-R4.json e coordinator.py. L'adattatore originale coincide. I due verbali F06 e i due file del percorso f06-release-v1 non sono presenti nel percorso canonico esaminato. I verbali nella replica sono approvazioni tecniche offline del codice comune.

Il riscontro documenta un disallineamento prima dell'ammissione. Per riprendere la prova servono un pacchetto qualificato e un binding approvato contro gli stessi byte installati. La verifica ha letto i percorsi canonici, confrontato nuovamente CURRENT.json al termine e non richiesto l'ammissione. Nessun avvio PixInsight.

Il verificatore Node accetta la directory candidata e un oggetto JSON con currentSha256, l'impronta canonica registrata nel riscontro. Il controllo Python usa verifica-soggetto.py della candidata con la stessa directory e il runtime fissato nel soggetto.