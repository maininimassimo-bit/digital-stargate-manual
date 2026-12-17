# BKL-046 · Custodia della pipe del padre e riconciliazione R18 R8

ARB ha riesaminato il soggetto R7 ae8697bb4afb8fec538c8f27ab4da4bc96de774f77902e39943993ab2a397ed2 e verificato i 22 pin. Ha confermato i due correttivi d’archivio nel perimetro di replica. Il launcher completo resta bloccato. ARB ha riprodotto EPIPE non gestito sullo stream del padre e ha richiesto che il piano definisse come leggere una pubblicazione interrotta. Il banco bootstrap R7 ha terminato l’osservazione dopo una risposta ancora pendente. Da quel banco non è disponibile un risultato START verificato per R7.

La candidata R8 cattura gli errori sui tre stream, conserva la causa primaria e rifiuta nuovi comandi. Cinque casi con stream Node effettivi comprendono l’errore nella scrittura, tre eventi stream e la rottura durante la conferma UI. Il test di rilascio post-exit è stato ripetuto con il canale corretto e produce tre esiti identici alla replica precedente.

Il lettore in sola lettura verifica il lock esistente, i record del registro e i tre membri dell’archivio dopo un esito incerto. Otto casi includono un lock occupato, una ricevuta con prenotazione ancora attiva, un marcatore senza ricevuta, un marcatore rimosso e una prenotazione successiva. Il test verifica gli hash dei file osservati prima e dopo. Il piano proposto R8 distingue la directory visibile, il marcatore e il rilascio verificato.

R8 è congelata come soggetto 7bbe904430a851e15e03e5df0617fb038e7b0f79e69f65bba49aac1ea00048af. I test qui inclusi operano in replica. Il test integrato del CLI con entrambi i descrittori e un testimone è separato. Nessuna approvazione operativa, ammissione canonica o esecuzione PixInsight.

Riproduzione su DSG-Shared: Node con --unhandled-rejections=strict per pipe/collauda.cjs e percorso JSON assente; Python isolato per lettore/collauda.py e percorso JSON assente. Per la prova di rilascio usare anche pipe/replica-rilascio/collauda.cjs con il percorso Python.