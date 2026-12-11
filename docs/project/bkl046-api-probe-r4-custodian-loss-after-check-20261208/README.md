# R18 R2 · Perdita del custode dopo l'ultimo controllo di vita

Il banco riusa il componente di custodia della candidata Python R18 che alimenta la composizione R18 R2. Custode, padre e figlio sono processi Windows distinti. Il padre attende all'ingresso del callback, quindi crea un figlio Python innocuo. Un controllo mantiene il custode in vita. Nel caso di guasto il controller attende che il padre abbia superato il controllo di vita, fa terminare il custode, verifica la contesa sul lock e permette al padre di eseguire il callback.

Il figlio viene creato in entrambi i casi. Con custode vivo l'identità ottenuta dall'handle originale supera la verifica post-acquisizione. Con custode uscito prima della creazione, la verifica post-acquisizione rifiuta con R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED. Il padre conserva lo stesso oggetto processo, il secondo tentativo viene rifiutato e il figlio termina tramite il proprio ingresso controllato. Un osservatore indipendente verifica il PID e il FILETIME e rileva l'uscita dallo stesso handle. Il lock resta inaccessibile ai tentativi rilevati prima della creazione, con il figlio vivo e dopo la sua uscita. È riapribile dopo l'uscita dei proprietari della custodia. I tre record di replica sono intatti e la ricevuta di rilascio è assente.

La prova rende esplicito il limite del controllo di vita: la perdita del custode successiva al controllo può precedere una creazione effettiva del processo. È evidenza per il riesame della semantica di trattenimento, su un figlio innocuo, e va distinta dall'esecuzione integrata dell'intero launcher. [Caso integrato prima dell'ultimo controllo](../bkl046-api-probe-r4-guardian-loss-in-transit-20261208/README.md)

L'archivio include le tre fonti verificate per SHA-256 prima dell'uso. Ripetere su DSG-Shared con Python, un file di destinazione assente e una directory di prova sul volume locale O:. Il banco usa solo repliche NTFS e non avvia PixInsight.

    python -I -S -B collauda.py replica.json O:\dsg-shared-runtime-v3
