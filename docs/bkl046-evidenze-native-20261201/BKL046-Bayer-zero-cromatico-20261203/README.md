# BKL-046 · Sensibilità dello zero cromatico Bayer

Lo studio riproduce i nove confronti ottici congelati usando lo zero mediano B−R stimato sulle stelle di calibrazione A. I campioni restano di 13 stelle di stima e 9 di verifica in IC 1805, 20 di stima e 19 di verifica in M8–M20. Le stelle di verifica restano fisse in ogni prova e sono escluse dalla stima dello zero.

Lo script esclude a turno una stella o un'intera regione dal campione di stima, esegue 4.096 ricampionamenti con reinserimento delle stelle di stima e ricalcola lo zero con le misure B delle stesse stelle. Posizioni, identità Gaia, ruoli e risultati di riferimento sono verificati sui quattro ingressi con SHA-256 fissato. Il rapporto include tutte le ricostruzioni e le due metà di calibrazione.

| Campo e risposta ottica, bilineare per parità | P90 di riferimento in A (mag) | P90 in A escludendo una regione (mag) | P05–P95 del P90 in A, ricampionamento (mag) |
| --- | ---: | ---: | ---: |
| IC 1805, Canon 400–720 nm | 0,0742 | 0,0640–0,0758 | 0,0632–0,0838 |
| M8–M20, Sony UV/IR + L-Pro | 0,1259 | 0,1088–0,1466 | 0,1077–0,1521 |
| M8–M20, IMX571 Siril + L-Pro | 0,1035 | 0,0965–0,1058 | 0,0963–0,1096 |

Lo zero ricavato dalla calibrazione B cambia di al massimo 0,0041 mag nei nove confronti. In M8–M20 la sensibilità alla regione di stima è maggiore con la risposta Sony, soprattutto per la ricostruzione bilineare. Gli intervalli descrivono il ricampionamento condizionato alle immagini e alle curve ottiche fisse. La calibrazione assoluta richiede ancora la risposta strumentale misurata e un campione indipendente. L'asse FILTER_COLOR/3 resta aperto. Zero avvii nativi e zero chiusure scientifiche.

Per riprodurre la verifica, passare a `verifica.py` le directory dei dati e di NumPy con `--sources` e `--packages` e indicare un nuovo file con `--output`.
