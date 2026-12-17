# BKL-046 MARS DECam · collaudo congiunto di R4 e del mandato

Su DSG-Shared il coordinatore installato ha gestito le prenotazioni di una replica su O:. Il processo Python ha mantenuto aperti gli handle del padre, del chiamante e del coordinatore. Node ha verificato l'identità Windows e riletto i record in un processo di osservazione separato, prima e dopo l'emissione del mandato e al consumo. Il launcher ha usato il payload effettivo del renderer per avviare un testimone. Il mandato è stato consumato una volta e la prenotazione locale è stata rilasciata dopo la verifica delle uscite.

Il collaudo ha impedito l'avvio con una firma valida su un payload diverso, con un marker di rilascio comparso durante la firma e con la variazione di un'unità nel FILETIME del record originale. I file della replica erano isolati e le alterazioni sono state ripristinate prima del rilascio di collaudo.

Il collaudo ha usato chiavi Ed25519 effimere e un profilo Gaia di prova. Il registro canonico è stato letto e lasciato senza prenotazione attiva. PixInsight è rimasto chiuso. L'ammissione in produzione, la verifica del profilo Gaia effettivo e la supervisione del processo scientifico restano da qualificare.
