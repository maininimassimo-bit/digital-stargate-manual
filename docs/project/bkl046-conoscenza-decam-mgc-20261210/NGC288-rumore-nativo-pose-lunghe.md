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
