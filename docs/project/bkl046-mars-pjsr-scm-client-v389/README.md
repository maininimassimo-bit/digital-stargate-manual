# BKL-046 MARS PJSR v389

Il launcher collega il client della named pipe alla verifica SCM. Legge il PID del servizio Windows, controlla il comando registrato, l'account, il SID ristretto, il privilegio atteso e la sessione. Prima della conferma della risposta confronta nuovamente PID e identità del processo. Il manifest aggiornato fissa 40 file del launcher.

La lettura SCM effettiva ha distinto un servizio Windows in esecuzione dal broker assente. Le fixture logiche hanno respinto stato fermo e SID, immagine o sessione diversi. Il preflight reale continua a rilevare R4 trattenuta e zero chiamate al firmatario.

Il broker operativo non è registrato. Questa prova non conferma la leggibilità del token SCM reale, le ACL del registro o il trasporto con il servizio installato. Serve ancora il collaudo UAC della sonda approvata. Il profilo UIA nativo e la prova scientifica restano aperti.