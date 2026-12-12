# BKL-046 · Matrice delle verifiche residue v697

La matrice collega le evidenze più pertinenti alle sette famiglie della milestone riaperta con PR #586. Conserva il testo dei 25 assi aperti e dei 19 criteri finali del registro v514, verificati contro gli identificativi in v620. I 17 riferimenti per famiglia sono riscontri collegati allo stato osservato, senza pretesa di copertura esaustiva. Per ogni riferimento si è verificata la corrispondenza tra i byte su H: e il blob nel commit GitHub osservato. [Riapertura della milestone](../BKL-046-REOPENING-2026-10-13.md) · [Matrice con le impronte](matrice-v697.json)

| Famiglia | Progresso delimitato | Verifica che manca |
| --- | --- | --- |
| CFA, dither e Drizzle | Test sintetici nativi, rianalisi dei pesi e riapertura di esiti negativi storici | Misurare separatamente l'errore di registrazione e la conservazione del flusso su campi indipendenti, poi usare casi discriminanti nella build 1719. |
| Fondo diffuso | Rilettura bit per bit di BN/DBE e del consumatore di LocalNormalization su casi fissati | Congelare campi riservati, maschere ed endpoint di flusso per separare fondo da sorgente diffusa. Replicare i rami nativi applicabili. |
| Filtri e colore | NGC 1850 restringe il residuo a una coppia e verifica il contributo di filtri, epoche e sorgenti vicine | Recuperare lo spettro 617 o un riferimento equivalente verificato, qualificare risposta e incertezza e confrontare con l'esecuzione nativa SPCC. |
| Rumore e flusso | Controesempio sulla covarianza del master e riproduzione numerica del consumatore XNML | Con visite disgiunte verificare la copertura degli intervalli di flusso con un riferimento fisico e uno stimatore disponibile senza verità sintetica. |
| PSF e campionamento | Confronti MUSE con profilo cromatico e posizioni indipendenti da HST | Separare calibrazione e verifica su campi riservati e misurare sorgenti mancate, errori di posizione e incertezza fotometrica. |
| Saturazione e sovrapposizione | Distinzione fra soglia operativa e input RGB, rilevazioni ripetute HST e fit congiunto MUSE | Usare pose corte e lunghe con flag fisici per misurare recuperi, mancati recuperi e falsi sdoppiamenti fuori campione. |
| Versione e backend | Evidenza archiviata 1706 e verifiche del caricatore in replica | Ottenere l'esito del bootstrap MARS, poi riconciliazione e ammissione canonica R4. Osservare grafica, custodia, uscita e lettura delle uscite native prima del confronto fra build. |

L'ultimo tentativo documentato del bootstrap è stato interrotto prima del supervisore durante l'elevazione. L'ammissione R4 richiede le disponibilità di memoria previste misurate al momento dell'ingresso, oltre ai controlli del coordinatore. [Ricevuta v508](../bkl046-mars-consenso-annullato-v508/riscontro.json)

La consegna storica nella PR #659 è a 237 rapporti originali verificati su 708. I restanti 471, la consegna integrale della conoscenza, il riscontro remoto delle dipendenze e la ricostruzione da copia nuova restano aperti. Il criterio di chiusura della riapertura richiede anche l'accettazione finale dell'Owner. Nessun criterio è stato promosso e nessuna famiglia è stata chiusa. [Audit Drizzle v696](../bkl046-conoscenza-drizzle-prove-v696/README.md)
