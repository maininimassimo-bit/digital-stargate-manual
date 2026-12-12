# BKL-051 — ricostruzione delle serie storiche 00 e 01

I rapporti RQ originali fissano ordine e SHA-256 dei 20 ingressi, compreso il payload UInt16 di ciascun XISF. Il ricalcolo riapre tutti gli ingressi su K: e produce quattro array Float64 da 5.944.320 valori ciascuno. La rilettura ricalcola tutti i valori e verifica i byte degli array. I due rapporti coincidono con SHA-256 77687f8a4425b46a2162262523298c6e6c559f02e331f86acb95707bca1ed34e.

L'aggiornamento sequenziale di Welford con moltiplicazione per il reciproco Float64 di 65.535 riproduce esattamente tutte e otto le statistiche riepilogative registrate da RQ: i due massimi scarti assoluti e i due rapporti massimi rispetto alle tolleranze per ciascuna serie. La divisione diretta riproduce sette statistiche su otto. Nella serie 01 entrambe le conversioni riproducono tutte e quattro le statistiche, pur restituendo 2.145 medie e 19.976 varianze tra loro differenti. Le statistiche aggregate sono quindi una verifica parziale. Per la verifica diretta per pixel delle serie 00 e 01 servono ancora i quattro XISF storici.

## Ricerca BLU06 su H: e J:

La ricerca nei 17 percorsi storici ha trovato un solo nome candidato, con dimensione difforme. Due percorsi hanno raggiunto il timeout; gli esiti delle altre 15 radici sono registrati nel rapporto. Il totale BLU06 resta 2.724 oggetti ricostruiti su 2.749.
