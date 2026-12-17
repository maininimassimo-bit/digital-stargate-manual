# BKL-051 F06 — Ricongelamento con un nuovo documento di fiducia

Due congelamenti consecutivi nella stessa area isolata su O:, con le stesse directory di pacchetto, output e ledger e con due serie di chiavi di prova. Il freezer e le correzioni provengono dal pacchetto F06 già archiviato. Il pin del documento cambia sia nel binding di deployment sia nella policy Python. Tra i 125 sorgenti Python cambia il solo modulo di ingresso. Cambiano l'indice, il manifest bootstrap e il soggetto di revisione. Coincidono il materiale del piano, il runtime e il manifest dei 24 moduli Node. Le 18 librerie native sono rilette dai riferimenti incorporati.

- Il loader accetta separatamente entrambi i soggetti verificati e respinge il primo con il bootstrap del secondo.
- Con la prima fiducia, le ricevute sintetiche del primo soggetto sono respinte per ambito quando si presenta il secondo soggetto.
- Con la nuova fiducia, le stesse ricevute sono respinte per firma. La catena sintetica firmata per il secondo soggetto supera il verificatore fino al controllo ACQUIRE in memoria.

Le chiavi private di prova sono effimere. La verifica in memoria non accede al registro e non acquisisce una prenotazione. Il file active.json è stato riletto prima e dopo e ha mantenuto la stessa impronta. Due repliche separate producono lo stesso riscontro. SHA-256 `68a8ada25d50b7ac3ee886a4ba6cb25b7e05876a8f864721fc6dea2472219081`.

La prova qualifica il passaggio tecnico successivo alla ricezione del documento attestato, senza attestare la fiducia di produzione o sostituire le revisioni sul soggetto definitivo. Nessuna esecuzione PixInsight.
