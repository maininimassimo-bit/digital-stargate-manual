# BKL-046 MARS DECam · broker Windows V3

Il broker usa una named pipe Win32 locale con un indirizzo vincolato al nonce dell'iscrizione. Il server offre una sola istanza, rifiuta i client remoti e verifica PID, FILETIME, sessione e immagine dichiarata dei due processi mediante handle mantenuti aperti. Le richieste di avvio e chiusura devono rispettare l'ordine e coincidere per operazione, prenotazione e sessione. La scadenza dell'iscrizione viene ricontrollata prima e dopo l'emissione. Il client conferma la ricezione solo dopo aver verificato il permesso.

Su DSG-Shared, il test tra processi distinti ha consegnato e confermato due mandati V3, firmati con Ed25519 e DPAPI CurrentUser. Due FILETIME difformi, un'azione fuori sequenza, una sessione diversa, un nonce diverso e un'iscrizione scaduta hanno impedito la firma. Un pacchetto di risposta alterato è stato rifiutato senza conferma.

Il collaudo ha usato il token interattivo di DSGSetup, chiavi effimere e riscontri R4 e finestra simulati. Il profilo di produzione prevede il SID del servizio e la sessione 0. La qualifica del token effettivo, dei diritti SID sulla pipe, della delega del servizio attraverso SCM e del collegamento alle fonti reali resta aperta. Il test non ha chiesto l'ammissione R4 né avviato PixInsight.
