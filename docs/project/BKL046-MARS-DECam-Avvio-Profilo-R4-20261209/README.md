# BKL-046 MARS DECam · mandato di avvio con profilo Gaia

Il candidato lega al mandato lo script generato, il bundle PJSR, il frammento XSPD e il contratto del profilo Gaia. Le preferenze ordinarie osservate sulla VM sono state aperte in sola lettura e mantenute sotto custodia durante il test. Il bundle è verificato dai byte incorporati nello script e il frammento è riletto e protetto insieme allo script fino all'uscita del processo originale.

Su DSG-Shared, R4 in replica ha associato il mandato al padre Python originale. Il testimone ha letto lo script e il frammento, Windows ha rifiutato l'apertura in scrittura ed è stata verificata l'uscita con codice 37. Il consumo è avvenuto una sola volta. Payload difforme, frammento alterato e impronta alterata del contratto sono stati respinti prima del consumo. Il verificatore Node ha inoltre rifiutato impronte installate difformi per frammento e contratto.

La firma e il soggetto V2 erano di prova. Le preferenze usate dal collaudo rappresentano l'istantanea corrente, ancora da accettare con il pacchetto completo in ARB e RQ. La prova non includeva la supervisione del processo PixInsight effettivo, il profilo Gaia nel processo nativo o l'accettazione scientifica. Il coordinatore canonico è rimasto senza prenotazione richiesta e PixInsight chiuso.
