# BKL-046 · Terminale PJSR candidato per Variable15

Il componente riusa il bootstrap e lo stream già archiviati. Dopo l’apertura del bridge verifica l’impronta del piano, raccoglie i campioni e richiede al chiamante la conservazione con rilettura della diagnostica completa. Invia il payload compatto allo storage legato alla prenotazione. Il marcatore di console viene emesso soltanto dopo avere verificato la ricevuta e l’uscita regolare del bridge.

Con API PJSR emulate, trasporto effettivo e scritture NTFS in registri isolati, la prova valida conserva la diagnostica, sigilla 72 casi e produce un solo marcatore. I sei casi negativi non producono marcatori. Un sigillo già scritto resta disponibile per l’analisi in caso di ricevuta difforme o chiusura anomala. Quando il processo simulato fallisce, il test verifica che il risultato negativo rimanga nella diagnostica.

Per riprodurre usare copie locali dei moduli elencati in impronte.json, collauda.cjs, una nuova directory di prova, predictions.json e un nuovo output. Il componente non include un punto di ingresso. Restano da integrare il fornitore di custodia della diagnostica, il launcher con supervisore, l’autorità R4 e le revisioni. Non è stato avviato PixInsight né modificato il registro canonico. [Verifica R4 in replica](../variable15-storage-r4-replica-20261203/README.md)
