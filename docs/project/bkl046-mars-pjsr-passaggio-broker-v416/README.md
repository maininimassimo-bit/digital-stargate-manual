# BKL-046 — Passaggio dalla custodia DPAPI al broker V2 v416

Il componente prepara in memoria la configurazione del worker, il file SCM e la configurazione del client. Confronta la busta DPAPI con le impronte del riscontro affidabile di bootstrap. Da quegli stessi byte ricava la chiave pubblica DER e il blob. Il worker e il client ricevono la stessa impronta della chiave pubblica. Il file SCM fissa l'impronta della configurazione del worker e il client fissa quella del file SCM.

Il controllo di autorità esistente verifica le firme ARB e RQ, il legame al launcher e al profilo, e la validità dell'iscrizione prima di produrre i file in memoria. L'impronta del broker proviene dal riscontro di bootstrap attestato in ingresso. Questa fase non emette firme di produzione e non consuma il nonce.

Il collaudo usa il manifest del launcher v389, chiavi di prova e un blob sintetico. Verifica le impronte incrociate e respinge blob alterato con hash interno ricalcolato, chiave pubblica inattesa, profilo diverso, impronta trust errata, verbale di un'altra catena, iscrizione scaduta, runtime diverso e identità directory fuori formato. Le repliche sono identiche. Il registro canonico è rimasto invariato.

Prima della produzione servono il riscontro del bootstrap sotto token SCM reale, l'identità delle directory letta dal posto in cui saranno installate, la verifica completa del manifest e del profilo da parte del launcher, e la pubblicazione protetta. Il componente non installa o avvia il servizio, non richiede ammissione e non avvia PixInsight.
