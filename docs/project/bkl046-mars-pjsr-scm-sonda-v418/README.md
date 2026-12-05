# BKL-046 — Avvio singolo della sonda approvata v375

Lo script richiama l'installatore v375 e il verificatore v390 dopo averne controllato le impronte. L'avvio, se richiesto da Windows PowerShell elevata, segue il controllo dell'installazione ferma e priva di riscontro precedente. Prima di chiamare SCM registra l'intento di avvio in un file creato in modo esclusivo nella directory protetta dell'installazione. Un successivo riscontro può essere riletto in modalità di sola verifica. Un tentativo presente, un risultato già presente o una installazione parziale causano un rifiuto. Scaduta l'osservazione, il comando lascia il processo al servizio e non ripete l'avvio.

Sono state collaudate ispezione e fixture su Windows PowerShell 5.1 e PowerShell 7. Le due edizioni producono riscontri equivalenti. L'ispezione rilegge gli 800 file della sonda approvata e conferma servizio, destinazione e tentativo assenti. Il collaudo non ha esercitato il ramo di avvio elevato. Nessuna modifica a R4 e nessuna esecuzione PixInsight.

Il verbale ARB per il distinto pacchetto v417 registra quattro rilievi da chiudere. Il materiale è approvato entro il perimetro offline. La revisione non autorizza la prova privilegiata del bootstrap.
