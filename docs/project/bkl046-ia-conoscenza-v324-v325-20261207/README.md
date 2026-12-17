# BKL-046 · Inferenza locale sulle catene di conoscenza v324 e v325

Undici domande congelate sono sottoposte allo stesso modello locale Qwen2.5-1.5B Q4_K_M per tre seed e due catene. Il prompt riceve solo gli operandi risolti e il tipo di confronto. L’oracolo deterministico, i riferimenti e gli SHA-256 restano fuori dal prompt. Le due catene cambiano soltanto la disponibilità degli operandi. Il server di inferenza usa CPU, modalità offline e la sola interfaccia di loopback.

| Catena | Corrette | Astensioni su casi decidibili | Errori su casi decidibili | Sì con evidenza mancante |
| --- | ---: | ---: | ---: | ---: |
| v324 | 20/33 | 7 | 1 | 5 |
| v325 | 19/33 | 7 | 7 | 0 |

Sei domande diventano decidibili con v325. Il modello ne risolve correttamente 12 risposte su 18. Le 15 coppie con prompt e seed identici hanno mantenuto la stessa etichetta. Variando il seed, la decisione cambia per tre domande con v324 e due con v325. Il confronto riguarda casi già noti e un solo modello. VERSION_BACKEND/1 e VERSION_BACKEND/3 restano aperti.

Eseguire `verifica.py` con la directory del runtime locale congelato, la radice dei fascicoli di conoscenza v322–v325, `protocollo.json` e una nuova directory di uscita. Le due repliche hanno prodotto ricevute identiche.