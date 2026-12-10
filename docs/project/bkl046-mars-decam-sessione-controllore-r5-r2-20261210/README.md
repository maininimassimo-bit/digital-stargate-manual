# BKL-046 — Correzione del formato dell'identità del launcher

L'adattatore conserva l'identità piatta per il controllore amministrativo e separa l'impronta dell'eseguibile dai quattro campi Win32 richiesti dal ponte nativo. Il collaudo con il ponte reale su DSG-Shared ha riprodotto il rifiuto della forma precedente e ha verificato che il figlio resta in attesa con l'identità corretta.

La correzione riguarda il rilievo ARB sul formato. Il fascicolo revisionato resta immutato. Gli altri rilievi della revisione restano aperti, compresa la durata dell'autorizzazione alla chiusura. Nessuna modifica SCM o richiesta di ammissione canonica. PixInsight è rimasto chiuso.