# BKL-046 · Esecuzione PJSR del confronto di copertura

Il corpo PJSR riceve il [manifest di staging](../cfa-staging-copertura-20261203/) dal futuro launcher revisionato. Verifica prima di eseguire le venti serie, i sedici XDRZ per serie e l'assenza di esporti preesistenti. Rilegge i parametri del processo DrizzleIntegration, registra il sorgente effettivo della configurazione e raccoglie i due identificativi di uscita. Salva due FITS lineari da 64 bit per caso, con la struttura attesa dal [comparatore](../cfa-comparatore-copertura-20261203/). La finestra dei pesi conserva la sua classificazione in sospeso fino alla verifica nativa.

Il collaudo Node con API simulate ha prodotto 40 esporti nei venti casi e ha esercitato sei rifiuti. Ha rilevato file preesistenti, sidecar diverso, parametro assente, errore di integrazione, finestra preesistente ed errore di scrittura. La funzione chiude soltanto le finestre associate agli identificativi nuovi e verificati. Il supervisore dovrà conservare gli errori e gestire le uscite parziali.

Il corpo non legge il registro R4. Prima di usarlo, il launcher deve autenticare l'ammissione, il processo originale, il manifest e le impronte sul disco e conservare ricevuta, console e codice di uscita. Per riprodurre il collaudo, passare copertura.js a collaudo.cjs in Node. Nessuna prova nativa eseguita.
