# BKL-046 DECam V4. Accesso del servizio ai processi del launcher

L’adattatore del launcher mantiene il processo chiamante, il custode R4 e il padre scientifico originali. Dopo il legame FD3 e prima della consegna al broker, un helper verifica la relazione fra i tre processi, la sessione e il FILETIME del padre. Concede al SID dell’operatore soltanto interrogazione limitata e attesa, rileggendo ogni processo dopo l’operazione. Le pipe e gli oggetti dei processi originali rimangono in custodia all’adattatore R4.

Il secondo adattatore applica i medesimi diritti al processo figlio immediatamente dopo l’avvio autorizzato. Mantiene l’oggetto e l’handle originali. In caso di esito incerto conserva il processo e rifiuta un nuovo tentativo.

Il collaudo del launcher usa l’adattatore FD3 installato con un registro in replica. Il test separato dell’avvio usa un eseguibile testimone. Per l’installazione resta da includere il secondo adattatore nel pacchetto congelato del padre scientifico e da provare i diritti con il SID effettivo in sessione 0. Nessuna ammissione canonica e nessun avvio PixInsight.
