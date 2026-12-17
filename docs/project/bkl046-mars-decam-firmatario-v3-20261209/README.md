# BKL-046 MARS DECam · firmatario V3 e preparazione dell'avvio

Il padre Python scrive e protegge da apertura in scrittura lo script PJSR, il frammento XSPD e il manifest canonico prima di chiedere il mandato. Il firmatario Node rilegge i tre file, verifica la corrispondenza con il programma revisionato e ricontrolla la prenotazione prima e dopo la firma. Il padre ricontrolla custodia e scadenza, consuma il mandato e avvia il processo dal contesto originale.

Su DSG-Shared, il collaudo di avvio ha usato il coordinatore R4 in replica, il padre Python originale e un processo testimone. Nel caso valido il firmatario ha emesso un mandato con Ed25519 e DPAPI CurrentUser. Il testimone ha verificato l'impronta di tutti e tre i file, ha osservato che Windows respingeva le relative aperture in scrittura ed è uscito con codice 37. R4 in replica ha rilasciato la prenotazione dopo l'uscita del padre. Il mandato alterato è stato respinto e le difformità di frammento e contratto sono state fermate prima della firma. Il CURRENT canonico è risultato identico prima e dopo.

Il collaudo separato del firmatario ha verificato sei casi, inclusi firma di avvio e chiusura, rifiuto del riuso dopo ricreazione del firmatario e deriva di prenotazione durante la firma. In questi sei casi i riscontri di prenotazione e finestra erano simulati. Entrambi i collaudi usavano chiavi effimere. Il servizio installato per il bootstrap delle chiavi non qualifica il contesto SCM del nuovo firmatario.

Per la prova nativa servono ancora il firmatario qualificato nel suo contesto di esecuzione, l'osservazione indipendente della chiusura nello stesso flusso, la revisione del pacchetto completo e l'ammissione del coordinatore canonico. PixInsight è rimasto chiuso durante i collaudi.
