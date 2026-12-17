# BKL-046 N11B · Pubblicazione delle evidenze su H

Il supervisore conserva prima della chiusura una ZIP con immagine, testo della finestra, ricevuta numerica, registro PJSR, relativo record e prova. Il manifest associa ogni membro alla sua dimensione e impronta SHA-256. La ricevuta terminale lega l'esito dopo l'uscita all'impronta e alla dimensione della ZIP, alla prenotazione e alle evidenze verificate prima della chiusura.

La pubblicazione usa un file temporaneo nella stessa directory, flush, rilettura e rinomina Windows senza sostituzione. Il collaudo ha usato il percorso SMB del disco fisico H. Una collisione conserva i byte preesistenti. Se il controllo fallisce dopo la rinomina, i byte gia pubblicati restano disponibili per la riconciliazione e il chiamante riceve un errore. La procedura protegge dall'overwrite durante la pubblicazione e rileva le modifiche alla ZIP prima della ricevuta terminale. Le ACL, la firma di produzione e la revisione indipendente restano controlli distinti.

Il test ha riletto i membri per impronta, rifiutato la ricevuta terminale prematura e respinto le alterazioni e le collisioni. Ha inoltre verificato il caso incerto successivo alla rinomina. I contenuti erano sintetici. Nessuna prova PixInsight e nessuna richiesta di ammissione.
