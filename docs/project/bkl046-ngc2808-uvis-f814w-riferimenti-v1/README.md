# BKL-046 · Riferimenti UVIS per gli otto pixel esclusi nel nucleo

Verifica su quattro pose FLC di GO-11665 visita 05. Si usano le WCS distorte d'archivio sul chip 1 per proiettare i centri degli otto pixel esclusi nella posa lunga `ib4605gnq`. Il codice registra la distanza dal centro più vicino, le flag DQ e la maschera di ciascun campione. Il vicinato di quattro pixel è solo una verifica di supporto per un confronto successivo. Nessun flusso è interpolato o sostituito.

| Posa | Campione più vicino ammesso | Campione più vicino saturo | Tutti e quattro i vicini ammessi |
| --- | ---: | ---: | ---: |
| ib4605gnq, 1195 s | 0/8 | 5/8 | 0/8 |
| ib4605ghq, 1210 s | 3/8 | 5/8 | 1/8 |
| ib4605ggq, 50 s | 8/8 | 0/8 | 8/8 |
| ib4605glq, 50 s | 8/8 | 0/8 | 8/8 |

Le pose brevi contengono riferimenti validi nelle zone interessate. La seconda posa lunga rimane satura in cinque posizioni e offre un vicinato integro in una sola posizione. Le distanze dal centro del pixel arrivano a 0,446 pixel. Il confronto geometrico lascia aperta la stima della carica nelle pose lunghe e l'origine fisica delle flag.

Una prova di sensibilità può confrontare il replay precedente, con `driz_sep_bits=0`, con un replay che ammette il solo bit 256 nella costruzione del riferimento delle pose lunghe. Tutti gli altri parametri, le pose brevi, i FITS originali e i criteri fotometrici restano quelli già congelati. La variazione della maschera è l'endpoint diagnostico. La prova dovrà conservare tutti gli esiti delle 124 coppie e misurare separatamente la perdita di rigetti su controlli indipendenti dagli oggetti saturi. Il bit 256 indica saturazione di full well. Il bit 4096 è usato per il rifiuto di AstroDrizzle. [Manuale WFC3, flag UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps) · [Notebook STScI, configurazione AstroDrizzle](https://spacetelescope.github.io/hst_notebooks/notebooks/DrizzlePac/align_multiple_visits/align_multiple_visits.html)

Il confronto qui pubblicato è ripetibile, usa la stessa visita e aggiunge zero chiusure scientifiche.

