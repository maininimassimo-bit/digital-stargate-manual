# Contratto di binding per R11 e F06

Il coordinatore comune mantiene una sola radice e un solo registro di prenotazione. Il campo reviewedGuardianSha256 contiene l'impronta di coordinator.py. Il manifesto comune continua a vincolare coordinator.py e original-parent-adapter.cjs come previsto dai client R11. Il soggetto di revisione comune fissa anche handoff.cjs e i file del percorso F06 in una sezione distinta sottoposta alle due revisioni.

Il client F06 legge il soggetto operativo e il proprio trust dal descrittore F06 già previsto. Il nuovo binding deve verificare sia i byte del coordinatore comune e le due revisioni autentiche sia il soggetto e il mandato F06. Le firme tecniche di una replica non sostituiscono questi riscontri. I client rifiutano un hash di eseguibile assegnato al soggetto e l'inverso, un manifesto o un file sostituito, una revisione per un altro soggetto e una richiesta senza iscrizione valida.

L'installazione diventa qualificabile dopo la prova di esclusione reciproca tra launcher reali in replica, il preflight con le autorità fissate e un piano verificato di transizione del coordinatore installato. Questa proposta non modifica file canonici e non conferisce ammissione.
