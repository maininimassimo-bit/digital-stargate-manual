# BKL-046 · Controprova v10 della seconda verifica di CLOSE

La v10 consegna subito l'osservazione firmata, poi introduce nel solo emittente di replica un'attesa interrompibile di 1,54 s tra la prima e la seconda verifica di CLOSE. Il limite breve di 1.500 ms riguarda soltanto l'osservazione di CLOSE nella replica. La sequenza di controlli, i limiti del verificatore, il gate R4 e i binari installati sono invariati.

Otto casi della funzione isolata verificano selezione e trasparenza degli eventi, durata e stop. Il collaudo conta come rifiuto alla seconda verifica solo se registra il passaggio della prima, ZTF_PROBE_OBSERVER_TIME alla seconda, prenotazione trattenuta e assenza di prova di uscita o di ricevuta di rilascio.