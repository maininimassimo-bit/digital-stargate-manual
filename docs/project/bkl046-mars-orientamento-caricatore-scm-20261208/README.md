# BKL-046 · Caricatore SCM e revisione del consumo della richiesta

Il caricatore controlla l'impronta di Python e del manifest, poi trattiene i membri elencati con handle in sola lettura. I moduli Python dell'emittente sono importati dai byte verificati con Python isolato. Sono vincolate anche le dipendenze Node del bridge. Il collaudo ha caricato 20 membri e rifiutato un manifest difforme, dipendenze Python e Node alterate e una dipendenza Node assente dal manifest.

Il dispatcher verifica il claim e il riferimento all'iscrizione con il bridge prima di consumare il tentativo. Il collaudo ha respinto entrambi i valori alterati e ha poi accettato la richiesta valida per la medesima prenotazione. Una richiesta di stop ha interrotto l'attesa della connessione alla pipe di prova. Il primo tentativo di importazione ha evidenziato la risoluzione UNC di U: e il nome del modulo legacy caricato come file. Il collaudo riuscito usa la replica locale su O: e mantiene vincolato quel file.

Restano il riesame ARB, la verifica delle ACL per ingresso e consumo e la prova integrata con il token reale del servizio in Sessione 0. Nessuna modifica al servizio esistente, nessuna ammissione R4 e nessun avvio PixInsight.
