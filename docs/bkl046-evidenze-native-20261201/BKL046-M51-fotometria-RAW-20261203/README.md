# BKL-046 · Fotometria Bayer sui RAW di M51

Tre pose CR2 Canon EOS 6D, già verificate con Gaia, coprono 58 stelle comuni con spettri XP disponibili. Il programma riproduce integralmente il rapporto astrometrico congelato prima di usare i centroidi. Per ogni stella misura separatamente le parità rosse e blu del mosaico RAW RGGB, a raggio 6 pixel e con fondo mediano nell'anello 9–13 pixel. Tutte le 58 stelle superano i controlli in ciascuna posa. I controlli riguardano il bordo, i picchi vicini rilevati in verde, i conteggi minimi, il limite dichiarato dal decoder e un rapporto segnale-rumore indicativo calcolato sul solo fondo.

| Coppia di pose | Mediana dello scarto B−R (mag) | P90 dello scarto assoluto (mag) | P90 dopo sottrazione della mediana (mag) |
| --- | ---: | ---: | ---: |
| 1–2 | +0,0047 | 0,1510 | 0,1558 |
| 1–3 | +0,0236 | 0,1246 | 0,1259 |
| 2–3 | +0,0201 | 0,1298 | 0,1393 |

La dispersione rimane dopo la correzione di uno scarto comune. Le misure usano i campioni originali del sensore, con apertura a centri di pixel. Le tre pose appartengono alla stessa serie. Le differenze possono includere il sottocampionamento per parità, il rumore, la risposta locale e i residui astrometrici. Questa prova misura la ripetibilità strumentale e lascia aperti il confronto fra ricostruzioni e la calibrazione rispetto a una risposta ottica misurata. Zero avvii di PixInsight e zero chiusure scientifiche.

Lo script accetta `--sources`, `--packages`, `--vc`, `--wheel` e un nuovo `--output`. Verifica il rapporto di riferimento, i RAW e il wheel prima del replay. Il wheel Windows CPython 3.12 è archiviato con lo studio e il suo SHA-256 è fissato nel codice. [Release rawpy 0.25.1](https://pypi.org/project/rawpy/0.25.1/)
