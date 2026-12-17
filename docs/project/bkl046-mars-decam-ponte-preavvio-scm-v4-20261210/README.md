# BKL-046 MARS DECam — ponte prima del servizio SCM

Il dispatcher R3 richiede nel passaggio di consegne il PID e l'istante di creazione del ponte prima che il servizio parta. Il launcher può ora avviare il ponte in attesa, acquisirne l'identità, costruire il passaggio di consegne e collegare lo stesso ponte al processo del servizio quando questo è disponibile. Il ponte verifica l'identità del launcher all'avvio e lega il servizio all'osservazione SCM e all'handle del processo.

Il costruttore preserva gli identificativi NTFS a 64 bit. Li riceve come stringhe decimali da Node e li serializza come interi JSON esatti per il dispatcher Python. Le directory di prova reali includevano un identificativo superiore al massimo intero sicuro di JavaScript.

- riscontro-ponte.json registra il collaudo con processi Windows distinti, pipe reale e chiavi effimere. Le richieste alterate e il peer errato non ottengono conferma. Sono respinti anche lo scambio anticipato e il secondo collegamento.
- riscontro-consegna.json registra la verifica del formato con il dispatcher R3 e il rifiuto di identità duplicate o incoerenti e valori numerici già arrotondati.

Il collaudo usa un servizio simulato e non pubblica il passaggio di consegne protetto. L'integrazione con l'effettivo servizio ristretto in Sessione 0 e l'ammissione R4 restano da verificare prima della prova nativa con PixInsight.
