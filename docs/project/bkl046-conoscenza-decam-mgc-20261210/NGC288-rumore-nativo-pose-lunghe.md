# Rumore sui pixel nativi delle pose lunghe di NGC 288

Il confronto usa otto coppie MAST FLT/FLC da 130 secondi, quattro per visita, e 32 finestre di 128 × 128 pixel per esposizione, per un totale di 256 finestre. Per ogni coppia usa lo stesso insieme di pixel validi, con DQ zero in entrambe le immagini, ERR positivo e selezione del fondo sul FLT. Il confronto misura le differenze tra pixel a uno e quattro passi lungo ciascun asse del rivelatore, normalizzate per gli ERR dei due pixel.

| Asse | Distanza in pixel | FLT, pose da 130 s | FLC, pose da 130 s | FLT, pose da 10 s | FLC, pose da 10 s |
|---|---:|---:|---:|---:|---:|
| x | 1 | 1,038 | 1,059 | 1,005 | 1,023 |
| x | 4 | 1,090 | 1,103 | 1,022 | 1,041 |
| y | 1 | 1,037 | 1,042 | 1,006 | 1,013 |
| y | 4 | 1,078 | 1,097 | 1,013 | 1,032 |

La tabella riporta la mediana delle dispersioni robuste tra finestre. Il riscontro conserva anche le mediane per esposizione e visita. Le pose brevi sono due e riguardano lo stesso campo. Restano da qualificare la calibrazione del rumore assoluto e il contributo delle correlazioni da ricampionamento.

[Riscontro con misure per esposizione e visita](NGC288-rumore-nativo-pose-lunghe.json).

## Residui del fondo in apertura

Sulle stesse pose si misurano aperture da 2 e 4 pixel, con anello da raggio + 2 a raggio + 5. Ogni misura usa lo stesso supporto per FLT e FLC. Gli ERR sono propagati con pesi unitari nella regione centrale e pesi negativi nell’anello. Il supporto richiede DQ zero, ERR positivi, valori finiti, selezione del fondo sul FLT e copertura minima totale e per quadrante.

| Raggio | Aperture accettate | Aperture respinte | FLT, intervallo tra esposizioni | FLC, intervallo tra esposizioni |
|---|---:|---:|---:|---:|
| 2 px | 6498 | 2718 | 1,076–1,253 | 1,089–1,253 |
| 4 px | 4013 | 5203 | 1,251–1,491 | 1,244–1,466 |

La dispersione misura i residui in aperture selezionate come fondo e include effetti residui del cielo. Il denominatore assume ERR diagonali. Le aperture per i due raggi appartengono agli stessi campi e il confronto lascia aperta la stima della covarianza.

[Riscontro con misure per esposizione e raggio](NGC288-rumore-nativo-aperture-pose-lunghe.json).
