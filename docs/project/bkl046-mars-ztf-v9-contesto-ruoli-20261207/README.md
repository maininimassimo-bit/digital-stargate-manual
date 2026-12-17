# BKL-046 MARS/ZTF v9, passaggio del contesto R4 ai ruoli

Il controllore invia il contesto R4 su una pipe locale distinta per ruolo. Il ricevente confronta il PID attestato da Windows, riapre i tre record R4 e conferma l'impronta del messaggio. Il controllore consegna al padre scientifico il contesto solo dopo le conferme dei ruoli selezionati. Il ruolo firmatario richiede Sessione 0 e l'identita ristretta del servizio.

Nel collaudo con R4 in replica, il processo osservatore ha riaperto il contesto esatto e restituito la conferma prima dell'avvio della finestra Qt testimone. Una sessione errata, un destinatario diverso e una directory di lavoro alterata hanno bloccato l'avvio e conservato la prenotazione di replica.

Il collaudo positivo riguarda il ruolo osservatore in sessione interattiva. Il dispaccio effettivo del firmatario con token SCM ristretto e le revisioni ARB/RQ restano da qualificare. Nessuna ammissione canonica o chiusura scientifica.
