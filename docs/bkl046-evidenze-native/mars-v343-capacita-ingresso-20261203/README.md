# BKL-046 · Controllo della capacità prima della prenotazione R4

Il launcher candidato MARS v343 legge la capacità disponibile di O: dal proprio processo Node. Il minimo è un intero positivo in byte dichiarato nel deployment, il cui hash entra nel manifesto del launcher.

Il collaudo ha chiamato il punto di ingresso reale del launcher su DSG-Shared, verificando i pin installati di R4 e leggendo il volume reale. Fiducia, identità del processo e chiamata di ingresso R4 erano sostituite da componenti di prova. Il registro canonico è stato riletto e la sua impronta è rimasta uguale.

| Caso | Esito | Chiamate al punto di ingresso simulato R4 |
| --- | --- | --- |
| Minimo omesso | GAIA_LAUNCH_CAPACITY_POLICY | 0 |
| Minimo di tipo errato | GAIA_LAUNCH_CAPACITY_POLICY | 0 |
| Minimo di prova di 256 GiB con 230.883.328 byte disponibili | GAIA_LAUNCH_CAPACITY_LOW | 0 |
| Minimo di prova di un byte | Arresto volontario al punto di ingresso simulato | 1 |

La directory delle iscrizioni di prova è rimasta vuota. Nessuna ammissione reale, nessun avvio di PixInsight e nessuna qualifica scientifica. Il controllo misura lo spazio al momento della lettura. Il limite operativo resta da fissare nel deployment revisionato.

Archivio candidato verificato su H e su O, ospitato su K fisico. SHA-256 `7f68db5cf241ed437872488b90bc6352b999665a1c43b2a7f56db64fa64aeb10`.
