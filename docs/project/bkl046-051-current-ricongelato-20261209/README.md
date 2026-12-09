# CURRENT comune dopo il ricongelamento F06

Il compositore ricalcola il soggetto comune dai byte del soggetto F06 ricongelato. Accetta per questo passaggio soltanto le variazioni delle impronte dell'indice Python e del manifest bootstrap rispetto al launcher tecnico di riferimento. Richiede separatamente le impronte attestate di F06, soggetto comune e trust. Verifica le ricevute ARB e RQ sul soggetto risultante con il verificatore comune già vincolato.

Il collaudo usa la replica F06 verificata su disco e firme Ed25519 di laboratorio. I quindici casi precedenti di R4 restano nel dossier del coordinatore. In questa prova il compositore rifiuta il soggetto storico, due impronte esterne incoerenti, due firme valide per il soggetto storico, ricevute mancanti e legami ARB/RQ errati. Due composizioni con gli stessi dati restituiscono lo stesso CURRENT e la stessa policy RegistryIdentity dopo la verifica dei 17 file del coordinatore.

Per riprodurre, passare a collauda.cjs le directory assolute del dossier comune e della replica offline. Il compositore produce i due candidati in memoria. Questa è una prova di composizione, senza scritture nel registro canonico o nel Registro di sistema, senza installazione e senza richiesta di ammissione.
