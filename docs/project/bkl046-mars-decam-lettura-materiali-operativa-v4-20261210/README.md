# BKL-046 DECam V4. Lettura dei materiali di avvio nel firmatario

L’ingresso del broker collega la richiesta al registro R4 canonico e avvia il firmatario con la struttura del piano verificata. Il sottoprocesso legge direttamente lo script di avvio, il frammento XSPD e il manifest nella directory operativa su O:. Il broker rifiuta una funzione esterna che fornisca al firmatario le impronte di avvio.

Il lettore verifica la catena ARB, RQ, iscrizione e operatore e rilegge l’identità della directory e la prenotazione R4 viva. Controlla che il manifest contenga il FILETIME del padre osservato e che il suo SHA-256 coincida con quello già misurato dal lettore dei materiali. Una difformità invalida l’ulteriore uso del lettore.

Il collaudo usa il renderer e il percorso FD3 già fissati, un testimone grafico e chiavi effimere. Verifica sia la riuscita della chiusura sia il trattenimento della prenotazione quando una prova grafica viene riproposta. Il collaudo separato dell’ingresso ha verificato il rifiuto del token ordinario sul broker e sul processo firmatario. L’installazione del servizio protetto e l’ammissione canonica richiedono ancora i riscontri di produzione.
