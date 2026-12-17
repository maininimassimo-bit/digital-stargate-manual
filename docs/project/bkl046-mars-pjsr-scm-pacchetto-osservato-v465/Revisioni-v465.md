# BKL-046 — Revisione dell’installatore v465

ARB e RQ approvano la sola installazione amministrativa del pacchetto v465, senza SCM. L’installatore, il manifest, i 14 file e le 23 voci dello ZIP sono stati ricalcolati. I due rapporti del collaudo Windows PowerShell 5.1 coincidono byte per byte. L’installazione effettiva richiede la rilettura di 14 file, il proprietario Administrators e DACL protette con i soli ACE Administrators e SYSTEM dopo la rinomina.

ARB ha verificato la correzione del PID in RUNNING, la custodia prima della registrazione e il rifiuto di un servizio preesistente. Ha condizionato la prima prova della sonda alla verifica di SeDebugPrivilege sullo stesso token elevato prima di Register. In v465 un esito negativo del controllo Python impedisce lo START ma lascerebbe già registrato il servizio. Il wrapper v466 sposta il primo controllo entro la custodia e prima della registrazione. La qualifica elevata resta da eseguire.

La revisione RQ ha riguardato soltanto l’installazione amministrativa. Nessuna directory di produzione è stata creata e nessun servizio, prenotazione o processo PixInsight è stato modificato.

