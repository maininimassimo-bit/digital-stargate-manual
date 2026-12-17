# BKL-051 F06 — ingresso di laboratorio per la sequenza da 336 pose

La sequenza di laboratorio conserva 16 blocchi connessi corretti per ordine e aggiunge 6 coppie di riconnessione per sessione. Comprende 56 blocchi e 336 pose. La chiave nuova include l’identità della coppia, oltre alla sessione, alla durata e al braccio. Senza quel numero, il censimento storico accorpa 16 blocchi e restituisce 40 chiavi. La validazione storica respinge comunque la telemetria estesa per ordine difforme. L’ingresso ufficiale respinge anche il nuovo descrittore per impronta non approvata.

Il collaudo usa la logica di validazione esistente in una copia isolata in memoria, con il solo censimento di laboratorio. Verifica la continuità dell’identità di connessione fra i blocchi e rilegge orari, configurazione, header e SHA-256 integrali dei 336 XISF sintetici. Il modello di temporizzazione opera sugli istanti e sulle pause prodotti dal banco. Il rango è cinque in entrambe le sessioni e resta un grado di libertà residuo. I coefficienti imposti sono recuperati entro 2,8 × 10⁻¹⁵.

I cinque controlli negativi coprono l’ingresso e la validazione storici, lo scambio dei blocchi, la discontinuità di connessione e l’alterazione della pausa registrata. Due esecuzioni hanno prodotto rapporti byte-identici su K:. I tempi e le differenze di pausa sono sintetici. Per un ingresso operativo servono un disegno revisionato, le misure effettive della camera, un nuovo congelamento delle impronte e i passaggi R4 previsti. Il piano operativo e i validatori installati non sono stati modificati.

[Audit di identificabilità e costi delle sequenze di riconnessione](../bkl051-f06-riconnessione-deriva-20261204/README.md)
