# BKL-046 MARS · Evidenza terminale M20

Il verificatore distingue un rifiuto esplicito per copertura da un errore generico. Richiede lo stesso tentativo, il consenso M20, l'identità Windows del processo e la sequenza del comando MGC. Controlla che prima e dopo siano file distinti con gli stessi byte. La revisione deve riferirsi ai byte esatti della console e alla porzione diagnostica attribuita al tentativo. Un trattamento pubblicato o un modello apparso durante il rifiuto produce un esito inatteso.

Due repliche hanno usato handle Win32 reali per custodire due snapshot del FITS codificato M20 e la console di prova. Il processo testimone ha fornito PID, sessione e tempo di creazione da Windows. Il custode ha respinto il rilascio finché il processo era vivo. Il verificatore ha conservato distinti 15 esiti, fra cui riuso del PID con ora di creazione diversa, alterazione di console o snapshot, assenza di diagnosi e modello inatteso.

Il messaggio e la revisione indipendente sono simulati. La prova reale dovrà legare la console e l'assenza di modello o trattamento a una sessione ammessa, poi acquisire la revisione del motivo nativo. Nessuna esecuzione PixInsight, richiesta R4 o chiusura scientifica. [Consenso per M20](../bkl046-mars-ztf-consenso-m20-20261204/README.md)
