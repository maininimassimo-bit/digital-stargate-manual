# Osservazione R4 sotto due blocchi

`osserva.py --inspect` usa il namespace canonico su DSG‑Shared. Se la preparazione è completa, apre entrambi i lock contemporaneamente e tiene aperte le catene delle directory, l’archivio e il file selettore di staging. Verifica le identità storiche, l’attributo di sola lettura dei lock, l’assenza di prenotazioni e i byte del selettore di staging. Due riletture devono coincidere. L’hash del JSON canonico dell’osservazione è l’input del catalogo per la generazione dell’intento.

Il riscontro documenta lo stato osservato sotto custodia. Il mandato resta necessario e il pubblicatore deve riacquisire i lock e verificare lo stato sotto custodia al momento di ciascuna scrittura.

Il collaudo NTFS ha osservato la contesa su entrambi i lock e il rifiuto di quattro casi. Sulla VM canonica, l’ispezione ha rilevato l’assenza di `state-v2`, del relativo `host.lock` e del selettore di staging. Il lock storico è privo dell’attributo di sola lettura. Il codice non crea i componenti mancanti né modifica gli attributi. La preparazione protetta e l’autorizzazione alla pubblicazione restano da qualificare.
