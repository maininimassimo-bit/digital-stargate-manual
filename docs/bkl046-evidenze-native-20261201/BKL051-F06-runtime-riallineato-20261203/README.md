# BKL-051 F06 · Riallineamento offline del bootstrap

Il congelatore della nuova candidata verifica un pin Python fornito dall'esterno e inserisce nella distinta percorso, versione e impronta dell'interprete che lo esegue. Restano in uso i controlli esistenti di origine del launcher, Node, sorgenti e fiducia. Il congelatore respinge un pin Python errato prima di creare il pacchetto.

Il punto d'ingresso esatto è partito su DSG-Shared come processo Python sotto Node. Con il manifest valido, il processo ha attestato la propria identità sul canale FD3 e ha respinto l'assenza di consegna sul canale FD4 con F06_HANDOFF_FRAME. Tre manifest isolati con pin esterno aggiornato ma versione, percorso o impronta dell'interprete errati sono stati respinti prima di FD3. I 34 controlli offline del launcher sono passati.

Il pacchetto di test usa la fiducia di fixture. Restano da congelare il soggetto operativo con fiducia di produzione, ottenere le revisioni e richiedere l'ammissione R4. Nessuna lavorazione nativa e nessuna nuova istanza PixInsight. Il pacchetto della replica è su O:, ospitato su K: fisico.
