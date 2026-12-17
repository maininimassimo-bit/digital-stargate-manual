# BKL-046 MARS ZTF v9 — Collaudo SCM a due canali

Il collaudo crea un servizio a richiesta monouso con SID ristretto e codice
copiato e verificato in una sottocartella protetta di Program Files. Verifica
entrambi i sensi di connessione, gli handle di processo attribuiti dal kernel
e il round trip DPAPI CurrentUser in Sessione 0. Scrive il risultato e tenta
di rimuovere soltanto il servizio e i file che ha creato. Il servizio
DSGMarsV13Operator deve rimanere fermo e disabilitato.

Il controllo di preparazione prova il rifiuto della shell ordinaria. Il
collaudo elevato resta da eseguire. Il test usa una sfida casuale e non un
permesso nativo, chiavi di produzione o record R4.
