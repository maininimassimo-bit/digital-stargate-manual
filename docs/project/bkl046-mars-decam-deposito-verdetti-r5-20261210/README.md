# Deposito protetto dei verdetti BKL-046

L'ingresso amministrativo riceve i byte esatti della richiesta, dell'approvazione, della politica, del verdetto e della relazione. Verifica prima la politica attestata dal titolare e invoca il preflight della copia protetta. Condivide il lock dell'attivatore. Pubblica i file con rinomina su NTFS e rende disponibile l'approvazione per ultima. Una ripresa riusa soltanto i file già presenti con gli stessi byte. Un conflitto richiede ispezione.

Il collaudo usa il preflight effettivo in una replica, con chiavi di prova e risposte simulate del canale Owner. Ha verificato il rifiuto della firma alterata, la ripresa da uno stato intermedio, la ripetizione idempotente e il rifiuto di sovrascrivere una relazione difforme. Il deposito non esegue operazioni SCM e non emette firme.
