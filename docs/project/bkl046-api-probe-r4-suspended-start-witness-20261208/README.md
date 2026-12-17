# R18 R2 · Avvio sospeso e ricontrollo della custodia

Il banco usa tre processi Windows distinti e gli handle originali della custodia del componente candidato R18. Crea un figlio Python innocuo con CREATE_SUSPENDED, conserva gli handle originali del processo e del suo thread iniziale, verifica la custodia e decide se riprendere il thread. Il solo codice del figlio crea un indicatore nella directory NTFS isolata. La prova verifica anche PID e FILETIME tramite un handle di osservazione separato. [Flag di creazione Win32](https://learn.microsoft.com/en-us/windows/desktop/ProcThread/process-creation-flags) · [Ripresa del thread iniziale](https://learn.microsoft.com/windows/win32/api/processthreadsapi/nf-processthreadsapi-resumethread)

| Caso | Il codice del figlio viene eseguito | Esito |
| --- | --- | --- |
| Custode vivo | Sì | La verifica riesce e il figlio termina a zero |
| Custode perso prima del ricontrollo | No | Il padre termina il solo figlio ancora sospeso tramite l'handle originale |
| Custode perso dopo il ricontrollo e prima di ResumeThread | Sì | La verifica successiva rileva la perdita del custode |

In tutti i casi il secondo tentativo viene respinto. Ai punti di controllo il lock rimane esclusivo e i tre record di replica sono intatti. Nei due casi con perdita del custode il registro di replica resta trattenuto senza ricevuta di rilascio.

L'avvio sospeso rende possibile una nuova verifica prima di eseguire il codice del figlio. La finestra fra questo controllo e ResumeThread resta riproducibile. Il prototipo usa gli handle Win32 restituiti da CreateProcess, mentre il launcher attuale richiede l'oggetto subprocess.Popen originale. Il cambio richiede una decisione sulla semantica accettata da ARB e una revisione del contratto degli handle e dell'uscita se si adotta il prototipo. Il banco non modifica il launcher installato e usa soltanto una replica. [Caso con creazione ordinaria](../bkl046-api-probe-r4-custodian-loss-after-check-20261208/README.md)

Ripetere su DSG-Shared con Python, un file di destinazione assente e una directory di prova locale O:.

    python -I -S -B collauda.py replica.json O:\dsg-shared-runtime-v3
