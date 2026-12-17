# BKL-046 MARS PJSR v387

La candidata trasferisce la ricevuta firmata del broker attraverso una named pipe Win32. Il processo Python dichiara il proprio PID al server, che lo confronta con il PID osservato dal kernel. Prima dell'ACK, Node rilegge l'identità attesa del server e verifica chiave, challenge, scadenza, nonce e impronte della ricevuta. Il client può usare la prova una sola volta.

Con una named pipe reale e processi di prova separati, il caso valido ha inviato l'ACK. PID atteso errato, identità cambiata e ricevuta alterata sono stati respinti senza ACK. Il broker di prova usa una funzione di consumo simulata. Nessun servizio SCM, avvio PixInsight o ammissione canonica.

ARB ha approvato la v386 per il collaudo offline registrato sull'albero completo. Restano da rendere autonomo il collaudo da ZIP e da risolvere la discrepanza tra durata della ricevuta e preflight ripetuto. Per il servizio reale servono attestazione SCM e token, ACL, trasporto agganciato al launcher e profilo UIA nativo.