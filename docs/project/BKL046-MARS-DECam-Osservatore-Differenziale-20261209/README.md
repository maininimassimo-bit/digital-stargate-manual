# BKL-046 MARS DECam · osservazione R4 del padre originale

L'osservatore rilegge CURRENT, manifest, codice del coordinatore e record attivi. Per la prenotazione controlla che active e acquisizione coincidano, che il record del padre mantenga PID, FILETIME esatto e PID del chiamante e che la ricevuta di rilascio sia assente. Tiene aperti gli handle Windows di chiamante, coordinatore e padre. Dalla stessa osservazione espone i campi per il renderer Python e il verificatore Node.

Su DSG-Shared il codice effettivo del coordinatore ha ammesso e rilasciato un processo testimone in una replica isolata. I due record originali della replica sono stati riletti dopo il rilascio. Il collaudo ha rifiutato una variazione di un'unità nel FILETIME, una sessione difforme, un cambio di impronta del record originale e la presenza di un marker di rilascio.

Il registro canonico era senza prenotazione attiva e non è stato usato per chiedere ammissioni. PixInsight è rimasto chiuso. L'integrazione con il coordinatore protetto, il firmatario e il profilo Gaia effettivo richiede ancora il collaudo nello stesso flusso.
