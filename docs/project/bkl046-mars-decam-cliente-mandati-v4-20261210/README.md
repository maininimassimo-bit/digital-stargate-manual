# BKL-046 DECam v4 — verifica dei mandati prima della conferma

Il client espone la funzione di firma richiesta dalla sessione v4.
Verifica la firma del mandato, la richiesta esatta, l'iscrizione, la
scadenza e la continuita' dei record R4 prima di consentire al trasporto
di confermare la ricezione. Ripete la verifica dopo la conferma.
Il controllo crittografico e' condiviso con l'autorita' che consuma
i mandati al momento dell'azione.

Il collaudo con chiavi effimere ha confermato due mandati e ha respinto
dieci casi negativi, inclusi una firma alterata, una risposta scaduta
e il cambio dei record R4 fra avvio e chiusura. Il trasporto era
simulato. Resta da collegare il client alla named pipe del servizio
ristretto e collaudare quel collegamento su DSG-Shared.
