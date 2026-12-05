# NGC 288 · Controllo con dark acquisiti in periodi disgiunti

Il controllo usa il riferimento precedente e quello successivo ai due dark standard storici, nello stesso ramo WFC delle mappe DARKFILE dei contesti CRDS hst_1328 e hst_1337. I file provengono dallo stesso rivelatore e da periodi estranei alla costruzione dei riferimenti originali. Le intestazioni riportano 16–19 giugno e 11 agosto–6 settembre 2006, a fronte di 10–14 luglio e 16 luglio–9 agosto 2006 per i riferimenti storici. La selezione è fissata in selezione.json. [Regole di mappatura CRDS](https://hst-crds.stsci.edu/static/users_guide/rmap_syntax.html)

| Maschera che segnala la coordinata ricorrente | Coordinate | Con bit 16 in entrambi i dark separati | Mediane dark precedente, sui due chip | Mediane dark successivo, sui due chip |
| --- | ---: | ---: | ---: | ---: |
| Solo FLT | 916 | 765 | 7,22–7,39 e⁻/s | 3,97–4,04 e⁻/s |
| Solo replay FLC | 1760 | 1620 | circa 6,68 e⁻/s | 3,89–4,03 e⁻/s |

Le coordinate osservate in una sola visita hanno mediane di circa 0,003–0,006 e⁻/s, sui due chip e nei due dark. Il controllo conferma che molte coordinate discordanti presentano corrente elevata anche nei riferimenti estranei alla calibrazione delle pose. Rimangono da attribuire i singoli flag 4096 e da confrontare il comportamento di PixInsight sui dati nativi. Le due valutazioni usano maschere ed esposizioni con impronte fissate.
