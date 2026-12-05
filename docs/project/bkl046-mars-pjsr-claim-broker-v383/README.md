# BKL-046 MARS PJSR v383

Il launcher candidato delega il consumo del nonce al broker. Il client non crea marcatori nel workspace. Prima di ACQUIRE richiede una ricevuta con firma valida, challenge casuale, impronte del soggetto, dell'iscrizione e del permesso, e scadenza verificabile. Firma e contesto sono verificati anche per il profilo UIA del soggetto V2. In caso di risposta incerta, il client non ritenta.

Il collaudo usa chiavi temporanee, marca realmente NTFS e usa un trasporto simulato. Una risposta persa lascia il nonce consumato. Un nuovo client non riesce a riusarlo. Una firma alterata, una chiave o un challenge diversi e un permesso scaduto sono respinti. Nel preflight reale la prenotazione R4 ha bloccato l'accesso prima del firmatario o del broker.

Restano da collegare e qualificare il trasporto effettivo, l'ACL del registro sul token reale del servizio e il nuovo manifest integrato. La fixture NTFS non dimostra i diritti effettivi del servizio in produzione. Nessuna prova nativa o scientifica.