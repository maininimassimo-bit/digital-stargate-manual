# BKL-046 MARS v12 · Verifica di ingresso dei mandati

Il modulo collega l'impronta di un'attestazione ottenuta da un canale indipendente al fascicolo di revisione, al manifesto delle identità canoniche, alla ricevuta dell'emittente, al soggetto e al trust. Il verificatore delle firme controlla poi ARB, RQ, il mandato e la fase richiesta. Il mandato deve scadere entro la validità dell'attestazione.

Due repliche identiche hanno accettato entrambe le fasi con chiavi di laboratorio e respinto dodici casi difformi, fra cui la sostituzione del fascicolo, del manifesto, del trust o della ricevuta dell'emittente, l'assenza dell'impronta autentica, lo scambio di fase, il mandato oltre la scadenza dell'attestazione e la manomissione dell'esito della chiusura.

Il chiamante operativo dovrà procurare e attestare l'impronta esterna, verificare l'identità dell'emittente da una fonte indipendente e caricare i moduli esatti fissati dal soggetto. Il modulo controlla la corrispondenza dei byte della ricevuta; la provenienza e la semantica della ricevuta richiedono la verifica operativa separata. Il collaudo usa ricevute sintetiche, non emette mandati reali e non modifica il registro.
