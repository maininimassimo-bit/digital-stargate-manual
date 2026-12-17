# BKL-046 ? Geometria delle due pose e identificabilit? del residuo CCD 2

La ricostruzione WCS ritrova un solo CCD associato per ognuna delle 1.306 aperture gia' misurate. Classifica entrambe le pose e registra la posizione dell'apertura sui due CCD.

| Presenza del CCD 2 | Stelle |
|---|---:|
| Solo nella posa di riferimento | 0 |
| Solo nella posa associata | 198 |
| In entrambe le pose | 260 |
| In nessuna delle due | 848 |

Una scala comune per coppia, stimata sulle 848 stelle che escludono CCD 2 da entrambe le pose, lascia negative tutte e otto le mediane del gruppo CCD 2 in entrambe. Le mediane del gruppo CCD 2 nella sola posa associata sono negative in cinque coppie e positive in tre. I risultati per bande di posizione sono esplorativi e risentono dell'occupazione irregolare delle bande. Un unico fattore moltiplicativo del CCD 2, identico nelle due pose, si annullerebbe nel rapporto di una stella CCD 2 in entrambe le pose. Rimangono compatibili le variazioni fra pose e gli effetti spaziali o legati alla geometria.

Nelle otto coppie la posa nominale precede sempre l'offset, con distacchi tra 278,4 e 353,8 secondi misurati da DATE-OBS. L'inventario dei soli metadati trova 1.120 combinazioni nominale/offset complete, nello stesso giorno UTC, in 42 notti del 2003. Tutte hanno la posa nominale per prima. Le combinazioni possono condividere pose. Con i filtri dichiarati e un intervallo fra 240 e 420 secondi non emergono nemmeno controlli ripetuti dello stesso puntamento. Questo indirizza la ricerca successiva verso altre durate o epoche, o una geometria con transizioni reciproche, da congelare prima di un nuovo confronto dei residui.

Il test prospettico v111 resta distinto da questa analisi post hoc. Il replay riproduce byte per byte la geometria e l'inventario. NOISE_FLUX/3 resta aperto. [Archivio ufficiale IGAPS](https://www.star.ucl.ac.uk/IGAPS/images/).
