# BKL-046 MARS/ZTF — supervisore locale delle baseline SPFC

Il supervisore usa una pipe Windows distinta per campo. Controlla l'identità del processo sotto ammissione durante il trasferimento, la sequenza dei messaggi e lo SHA-256 dei byte. Richiede la verifica del profilo spettrale prima e dopo la calibrazione. Registra gli ordinali di avvio, fine e rilettura e permette la custodia dello XISF solo nell'ordine previsto. Prima di restituire la ricevuta, rilegge tramite NTFS le sette proprietà SPFC. Il campo M20 richiede il consenso verificato dal callback del padre.

Il banco collega i due hook JavaScript e il custode Python attraverso pipe e processi reali. Conferma Orion e M20 e rifiuta nove casi tra cui PID estraneo, scope e byte alterati, ordine errato, perdita della prenotazione, discrepanza nello XISF e M20 senza consenso. I campioni XISF, il profilo spettrale e il callback di ammissione appartengono al laboratorio.

Restano l'aggancio al profilo effettivo nella sessione PixInsight e a MARS, il collaudo SCM, le revisioni ARB e RQ e l'ammissione R4 per la prova scientifica. Nessun avvio PixInsight o chiusura scientifica.
