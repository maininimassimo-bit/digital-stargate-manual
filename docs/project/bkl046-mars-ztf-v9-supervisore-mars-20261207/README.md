# BKL-046 MARS/ZTF — supervisore locale degli hook MGC

Il processo originale chiama gli hook MGC tramite una pipe Windows locale associata alla prenotazione e al campo. Il padre controlla l'identità Windows del client, il permesso di continuazione, il modello di ordine dei comandi e gli ordinali di avvio, fine e rilettura. Il descrittore vincola la baseline SPFC e l'atlante. Il padre trattiene il modello prima della rilettura del figlio e verifica indipendentemente i campioni XISF. Console e modello restano in custodia fino all'uscita del processo. Per un tentativo M20 senza modello conserva il riscontro e lascia la causa da determinare con una verifica indipendente.

Il banco rilegge l'atlante fissato attraverso lo stesso handle. Usa pipe, processi e custodia Windows reali con risultati MGC di laboratorio. Conferma il modello Orion e il tentativo M20 senza modello. Respinge dieci casi, inclusi PID estraneo, perdita della prenotazione, atlante e baseline diversi, ordinale difforme, M20 senza consenso e un file modello inatteso.

Restano l'integrazione dell'host PixInsight completo, il trattamento Orion, l'interpretazione indipendente della console M20, SCM, ARB, RQ e l'ammissione R4 per la prova scientifica. Nessun avvio PixInsight o chiusura scientifica.
