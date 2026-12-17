# BKL-046 · Identità del processo originale nel job Windows

Il tipo candidato conserva gli handle originali di CreateProcessW e impedisce una seconda creazione o ripresa. Il processo è creato sospeso nel job con l'attributo JOB_LIST. Il padre cede l'handle temporaneo prima della ripresa, anche se la verifica di appartenenza fallisce. In caso di errore mantiene la prima causa e non ritenta una cessione dall'esito incerto.

L'innesto conserva le interrogazioni Win32 esistenti del supervisore, dichiarando la sostituzione del solo controllo sul tipo in primitive_binding. Il provider e il lettore della FILETIME d'uscita richiedono lo stesso oggetto originale e l'esecuzione ancora qualificata. Il codice zero dopo la revoca del job non consente la finalizzazione.

Il banco esercita il lifecycle candidato, il corpo esatto del supervisore con la variazione dichiarata, il provider e il lettore d'uscita. I cinque test usano veri processi innocui, veri Job Object e un indicatore di revoca di prova. Uscita a 17, revoche prima e dopo la ripresa e rifiuto di appartenenza al job impediscono la finalizzazione. I test rifiutano anche un oggetto Popen nel percorso del job e una seconda creazione. Il banco non qualifica l'evidenza UI di PixInsight o la sorgente di revoca operativa. Resta da collegare il tipo alla factory e alla prova autenticata del custode nell'intero launcher.

Riproduzione su DSG-Shared, da copia estratta, con Python 3.12:

    python -I -S -B collauda.py replica.json