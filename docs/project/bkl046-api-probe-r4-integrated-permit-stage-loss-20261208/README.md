# API-probe R4 · Perdita del custode durante la pubblicazione nel padre integrato

Il banco avvia entrambi i descrittori congelati del compositore consolidato e arriva a PREPARED su ciascuno, con 78 file controllati. Il padre originale e il custode operano su un registro NTFS isolato. Il wrapper sostituisce l'eseguibile al solo confine CreateProcess con il testimone Node, che interpreta il preambolo del candidato con sostituti delle API PJSR. Per ciascun descrittore il banco invia un solo start.

Nella prima replica il controller attende che il padre abbia scritto e sincronizzato il temporaneo. L'apertura concorrente è respinta. Il controller fa terminare il custode e lascia proseguire il ricontrollo originale. Il padre rileva CUSTODIAN_EXITED, rimuove il temporaneo e non rende disponibile il permesso. Il testimone termina l'attesa senza eseguire il marcatore. I tre record della replica restano identici e il rilascio è respinto.

Sul secondo descrittore il custode resta vivo. Il padre raggiunge RUNNING e il testimone esegue il marcatore una volta dopo avere verificato l'impronta del permesso nell'entry originale. La prenotazione di prova resta trattenuta e manca la ricevuta di rilascio.

Il collaudo verifica due descrittori e un solo punto di guasto nel percorso integrato. Rimangono da qualificare la semantica successiva alla pubblicazione, la chiusura completa e il runtime PJSR. Le firme del banco sono effimere. Nessuna installazione, ammissione canonica o esecuzione PixInsight.

Ripetere su DSG-Shared con gli ingressi fissati dal compositore e con il percorso logico del candidato libero.

    node collauda.cjs
