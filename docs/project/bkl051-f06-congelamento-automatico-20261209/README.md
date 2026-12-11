# BKL‑051 · Congelamento dalla PR #659 senza passaggi manuali

Il candidato individua il commento dell'Owner, acquisisce l'attestazione con il verificatore fissato e controlla che commento, commit e impronta siano rimasti gli stessi fra individuazione e consegna. Solo allora può preparare il pacchetto da sottoporre a revisione. Se esiste già un pacchetto per la stessa attestazione, rilegge l'attestazione, il trust e i due soggetti e riusa il pacchetto verificato.

Il collaudo ha prodotto e verificato 148 componenti con una consegna sintetica. Alla seconda esecuzione ha riusato il pacchetto senza crearne un altro. Ha respinto sia un commit cambiato fra ricerca e consegna sia un soggetto comune alterato dopo il congelamento.

L'esecuzione reale su DSG-Shared ha letto la PR #659 e restituito attesa dell'attestazione. Nessun pacchetto di produzione è stato creato. ARB, RQ, mandato e ammissione restano nei passaggi successivi. Il comando è invocato su richiesta e il caso collaudato di riutilizzo copre esecuzioni sequenziali.
