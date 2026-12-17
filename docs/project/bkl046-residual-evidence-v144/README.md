# BKL-046 · Sensibilità degli scarti LMC al trasporto Gaia tra epoche

La prova ricalcola tutti i centri, le maschere e le astensioni v142. Su 11 celle con ancore comuni e geometria sufficiente, un fit relativo usa separatamente una traslazione e un affine. Ogni fit usa solo le ancore, con penalità radiale Huber fissata a 0,35 px. I quattro rami valutano le stesse 444 occorrenze di verifica. I rami con trasporto sottraggono il movimento apparente individuale previsto da Gaia. I rami statici omettono quel termine come controllo diagnostico.

| Diagnostica | P90 minimo–massimo sulle 11 celle |
|---|---:|
| Traslazione con trasporto Gaia | 0,724–1,701 px |
| Affine con trasporto Gaia | 0,750–1,742 px |
| Traslazione senza trasporto individuale | 0,163–0,258 px |
| Affine senza trasporto individuale | 0,182–0,229 px |

Il fit affine non elimina gli scarti con trasporto individuale. Il ramo senza trasporto ha uno scarto inferiore in tutte le celle a parità di modello. Una dodicesima cella ha il minimo di stelle di verifica ma solo 18 ancore comuni e rimane fuori dal fit relativo.

Le WCS riportano un allineamento Gaia eDR3. Dai controlli disponibili non si stabilisce univocamente l'epoca effettiva della cornice o l'eventuale applicazione precedente del termine di moto proprio. Il controllo statico localizza una sensibilità al termine di trasporto e lascia aperta l'attribuzione fisica. Non costituisce una correzione approvata, non cambia le astensioni v142 e non prova l'accuratezza assoluta. Replay identico, zero esecuzioni PixInsight e zero chiusure scientifiche.
