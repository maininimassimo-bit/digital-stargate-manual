# NGC288 · Verifica della chiusura del testimone FITS

Il modulo ricalcola il riscontro della console e verifica l'identità dell'handle originale al momento dell'uscita. Lega alla prenotazione la chiusura ordinaria dalla finestra e verifica l'ordine temporale fra cattura, richiesta di chiusura e uscita. Il codice di uscita osservato sull'handle deve coincidere con quello del processo lanciato dal padre.

Due repliche producono lo stesso rapporto. Una lettura fallita e un codice di uscita diverso da zero restano registrabili come mancati superamenti. Dieci rifiuti coprono fra l'altro PID riusato, altra sessione, chiusura forzata e uscita precedente alla richiesta. I riscontri sono di laboratorio. Il modulo non richiede chiusure, non rilascia prenotazioni e non autorizza prove scientifiche.

L'integrazione con il processo padre deve fornire le osservazioni reali sullo stesso handle e sul ticket R4 effettivamente ammesso.
