# 30 Dor A826 — proiezione nominale dei pixel segnalati dell’IFU 24

Il confronto riguarda i 25 centri congelati del cubo combinato A826, alle coordinate zero-based x=222–226, y=286–290. Il replay rilegge i quattro grezzi ESO e riproduce esattamente il precedente inventario spettrale. Usa i coefficienti archivistici di traccia, lunghezza d’onda, geometria e astrometria. Per la rifrazione differenziale usa i parametri Filippenko del log di ogni posa e gli angoli parallattici del grezzo. Il riferimento spaziale è il centro nominale dei limiti geometrici dei 1152 slice. Le tabelle effettive prima della correzione di rifrazione restano un ingresso mancante.

| Posa UTC (2014-08-19) | Segnalazione più vicina a ±0,625 Å | Sopra 65500 ADU più vicino | Segnalazione più vicina a ±6 Å | Centri con DATA finito nel cubo singolo |
|---|---:|---:|---:|---:|
| 09:10:05.503 | 0,832″ | 2,609″ | 0,832″ | 25 |
| 09:21:26.136 | 1,621″ | 2,975″ | 1,621″ | 25 |
| 09:32:45.366 | 2,411″ | 3,484″ | 2,411″ | 5 |
| 09:44:05.439 | 3,201″ | 4,083″ | 3,201″ | 0 |

Il centro spettrale è 6568,74 Å in aria. Le distanze sono tra centri sulla griglia finale, usando 0,2″ per spaxel. Nessun pixel segnalato cade entro un quadrato di semiampiezza 1,8 spaxel attorno a un centro del campione anche ampliando la finestra a ±6 Å. Il quadrato è una verifica di sensibilità geometrica, distinta dal kernel o dai pesi effettivi del drizzle. Il conteggio DATA usa il pixel più vicino nella posa singola e verifica solo copertura al canale più vicino. La misura del residuo pubblicata in precedenza applicava invece criteri di campionamento e supporto diversi.

Il risultato indebolisce l’ipotesi di una sovrapposizione diretta dei centri dei pixel segnalati dell’IFU 24 al campione. Restano aperti la verifica dell’allineamento sulle tabelle di pixel effettive, il contributo dei flag o dei pesi individuali e gli eventuali effetti indiretti o in altri IFU. Le sorgenti ESO consultate per le formule coincidono tra le release 1.6 e 1.6.2 per le funzioni usate. Il log riporta 1.6.1. Nessuna prova PixInsight è stata eseguita.

Il rapporto contiene gli hash delle dipendenze, il riepilogo per posa, le quattro finestre spettrali e i conteggi entro raggi e semiampiezze prefissati. Lo script usa gli ingressi già archiviati su H: e genera un JSON deterministico in un file nuovo. I FITS originali restano sullo storage fisico.
