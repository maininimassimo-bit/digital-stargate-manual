# BKL-046 · R17-01 · Traccia dello script completo del probe

Il banco riesegue il builder originale e le sei sorgenti native fissate per SHA-256, comprese le funzioni del proprietario, gli array sintetici e le cinque invocazioni di hash del probe. Node esegue il testo generato con modelli di File, ByteArray, orologio, SHA-256 e console. Il token del permesso è deterministico ed esclusivo della replica. L'adattatore File osserva ogni operazione esplicita e rifiuta i percorsi estranei. Il decoder Python originale classifica i byte esatti del marker diagnostico.

| Caso | Scritture esplicite | Ricevuta nel modello | Marker ordinario | Decoder diagnostico |
| --- | ---: | --- | --- | --- |
| Ordinario | 1 | PROBE_PASSED | Presente | — |
| Permesso mancante o alterato | 0 ciascuno | Assente | Assente | ABORT |
| Cancellazione prima del permesso | 0 | Assente | Assente | ABORT |
| Cancellazione dopo la scrittura, prima della rilettura | 1 | PROBE_PASSED | Assente | HOLD |
| Cancellazione dopo la chiusura e la rilettura | 1 | PROBE_PASSED | Assente | ABORT |

Lo script accede esplicitamente solo ai tre nomi del modello nella propria directory: cancel.json, native-effects-permit.bin e probe-receipt.json. Il solo percorso di scrittura osservato è probe-receipt.json. La presenza dei byte PROBE_PASSED non dimostra l'esito ordinario. I casi dopo la scrittura mostrano che la diagnostica e il marker devono essere verificati insieme alla ritenzione e alla custodia prima di attribuire significato operativo al file. ABORT qui è la classificazione del decoder di soli dati, che non concede alcuna autorità di chiusura o rilascio. Il banco simula il flag di cancellazione e non equipara quel flag a una perdita di custodia verificata.

Restano da misurare gli accessi del binario PixInsight e dei suoi processi ausiliari fin dallo startup, il comportamento PJSR, i permessi effettivi sul filesystem e il traffico di rete. La traccia Node riguarda esclusivamente gli effetti espliciti del sorgente nel modello. Nessuna prova nativa, ammissione canonica o chiusura scientifica.

Da copia estratta su DSG-Shared, con Python e Node:

    python -I -S -B collauda.py replica.json
