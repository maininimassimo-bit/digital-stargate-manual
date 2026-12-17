# BKL-051 R4 · Rilievo ARB-APIOP-R4-001 con processi testimone reali

Il replay precedente usava figli simulati per verificare che un errore iniziale non facesse perdere il riferimento al figlio originale. Questa estensione usa dieci processi Node reali di breve durata. Carica i byte esatti di OwnedCommonAdmission indicati nel descrittore della prova storica su DSG-Shared e ne verifica l'impronta. I testimoni sono processi di laboratorio, con uscita controllata via stdin. I ruoli guardian e parent si riferiscono agli oggetti dati in ingresso al modulo.

Per ciascun ruolo viene eseguito un caso valido e quattro guasti iniettati sull'oggetto originale, durante la lettura del PID, degli stream o l'aggancio del listener close. Negli otto casi il modulo conserva l'oggetto figlio e la prima causa, rifiuta la custodia e mantiene il rifiuto dopo l'uscita del testimone. Nel caso del listener close non registrato, l'uscita è verificata dal collaudatore indipendentemente dal modulo e il record interno di chiusura resta assente. I due casi validi mantengono il legame al processo e osservano exit 0. Le due repliche producono SHA-256 ed73007dec9985b8b0b7079f10d74dc88243e7116e5a3a9ad77a0a827c921817.

In un passaggio separato il preflight della candidata scientifica F06 ha verificato 158 membri installati su O:, le impronte del runtime e sei file del coordinatore. Tutte e tre le verifiche di inventario vedono la sessione 0 e coincidono sul padre Node. Il risultato F06_RUN_PROCESS_INVENTORY corrisponde alla presenza dell'unica istanza PixInsight già associata alla prenotazione trattenuta. I record R4 originali sono stati riletti, senza ricevuta di rilascio.

Il replay con testimoni riguarda il modulo storico dell'API-probe e integra il replay simulato. Il preflight attesta separatamente la candidata F06. Non è stato lanciato il flusso scientifico e non è stata richiesta l'ammissione R4.

[Indice di conoscenza v21](../../bkl046-evidenze-native-20261201/DSG-conoscenza-BKL046-BKL051-v21-20261204/README.md)
