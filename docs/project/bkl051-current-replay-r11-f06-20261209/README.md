# CURRENT comune, replay degli ingressi BKL-051 R11 e F06

Il collaudo usa il compositore CURRENT dopo il ricongelamento e la replica F06 verificata su disco. Gli ingressi R11 e F06 verificano lo stesso CURRENT firmato con chiavi di prova. Il registro macchina candidato contiene la stessa impronta del CURRENT. Il replay ha verificato 38 riscontri, fra cui il rifiuto del soggetto F06 precedente in entrambi gli ingressi, la mancanza di fiducia e le configurazioni alterate. I tentativi di avvio sono intercettati da funzioni testimone senza processi reali.

Il client R11 esaminato appartiene all'API probe BKL-051. L'adattatore respinge la richiesta con milestone BKL-046 prima di consegnare un comando al testimone. Il risultato verifica due ingressi BKL-051 e non qualifica il client scientifico BKL-046. La composizione comune e le firme condivise restano il prerequisito da verificare quando disponibili in produzione. Nessuna modifica al registro canonico, nessuna ammissione e nessun avvio di PixInsight.

Per riprodurre collauda.cjs, passare la directory comune congelata, la replica offline F06, il JSON del replay Node/Python e il percorso del compositore CURRENT ricongelato.
