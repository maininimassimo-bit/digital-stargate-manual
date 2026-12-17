# Interfaccia per i revisori indipendenti BKL-046

L'interfaccia prepara il corpo esatto della prova di possesso e del verdetto, riceve la sola firma detached e controlla che corrisponda alla chiave pubblica del ruolo. Il firmatario esterno conserva la chiave privata nella propria custodia. Il risultato contiene i cinque file logici richiesti dal deposito protetto e lega il verdetto al verbale, alla richiesta, all'indice di installazione e ai soggetti misurati.

Il collaudo ha costruito due identità effimere separate sull'indice reale, ha respinto una firma presentata con la chiave del ruolo opposto e ha depositato un verdetto ARB di prova attraverso il preflight e il deposito della copia rilocata. La risposta di attestazione del titolare era simulata.

ARB e RQ hanno approvato il preflight e il deposito in replica sul commit `3542795e0aab03feca74848e3ecb6d91afcc96b3`, indice `26be93bd1d6c3c6a67aae03c5d2559b7dad1cc9a676c129c4ecb4823155d366d`. RQ ha riletto i 12 membri e ripetuto i due collaudi in directory temporanee. La produzione richiede le due chiavi di revisione in custodie distinte, il trust e la politica attestati dal titolare e la qualifica del servizio con il token reale in Sessione 0.
