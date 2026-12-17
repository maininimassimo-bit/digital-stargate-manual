# Confronto della prima posa A826 sui cinque canali OH

La posa MUSE.2014-08-19T09:10:05.503 ha un ritaglio storico ESO identificato da PROV1 e ARCFILE. Lo script confronta il cubo della posa rigenerata con quel ritaglio. La griglia celeste è quella già fissata dal cubo combinato. Il confronto richiede coppie spettrali dirette entro 0,01 Å e misura il supporto comune, le differenze DATA e STAT e il contrasto alle due distanze laterali già usate per A826. Il calcolo della varianza usa i termini diagonali del ricampionamento e non include la covarianza tra spaxel o canali.

Il collaudo su dati storici trova 14 spaxel validi comuni sui 25 del bersaglio e una differenza mediana di contrasto pari a zero. La perturbazione sintetica di sette unità nel canale centrale produce una differenza mediana pari a sette. Uno spostamento spettrale di 0,1 Å e una mancata corrispondenza dell'impronta del cubo interrompono il confronto. Due esecuzioni del controllo storico producono JSON identici.

Il candidato scientifico deve provenire dalla rilettura archivistica della prima posa con 24 IFU. Il collaudo qui documentato non contiene quella posa rigenerata. La combinazione finale delle quattro pose e la verifica scientifica restano aperte.

## Confronto delle quattro pose

L'opzione --pose seleziona il ritaglio ESO e vincola l'eventuale ricevuta scientifica alla stessa esposizione. La ricetta di confronto resta sui cinque canali OH e sulla griglia celeste comune. Il caso predefinito della prima posa riproduce byte per byte il rapporto precedente.

| Posa | Spaxel validi nel bersaglio su 25 | Corona di 1,5–6 arcsec | Corona di 6–10 arcsec |
| --- | ---: | ---: | ---: |
| 1 | 14 | 376 | 1668 |
| 2 | 15 | 238 | 1461 |
| 3 | 5 | 335 | 1441 |
| 4 | 0 | 457 | 1559 |

La quarta posa porta evidenza nelle due corone. Nel bersaglio centrale il ritaglio storico non sostiene una stima sui cinque canali. Il collaudo ha respinto una ricevuta della terza posa usata per la quarta e ha ritrovato nella corona interna una perturbazione sintetica di sette unità senza produrre una stima al centro. La mancanza di supporto è registrata con n=0. I nuovi rapporti sono controlli dei riferimenti storici e del comparatore. Restano da confrontare le uscite delle ricette A826 sui prodotti rigenerati.
