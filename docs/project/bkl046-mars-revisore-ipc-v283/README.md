# BKL-046 | Collegamento autenticato al revisore MARS

ARB ha respinto i due soggetti v6 confermando il blocco del produttore operativo e riproducendo due controlli mancanti sulla provenienza della cattura indipendente. La v7 avvia il launcher da un processo che custodisce la chiave operatore e collega Computer Use al servizio di firma. Il launcher richiede una risposta firmata a una sfida fresca prima di chiedere R4. La decisione si lega a una seconda sfida e a una verifica del record R4 originale prima e dopo l'osservazione.

Il test tra processi ha prodotto una decisione firmata sul materiale Qt archiviato. Ha respinto chiave errata, perimetro estraneo e servizio silenzioso. I controlli sulla cattura hanno respinto frame duplicato, campi di stato contraddittori, finestra estranea e trascrizione estranea. Il launcher invocato senza collegamento ha restituito MARS_REVIEW_IPC_PROVIDER_REQUIRED.

Il test v7 riusa i byte osservati nel collaudo v6. Restano da ripetere la catena v7 sul desktop attivo, la revisione indipendente e le due qualifiche console native. Nessuna ammissione canonica e nessun avvio PixInsight.
