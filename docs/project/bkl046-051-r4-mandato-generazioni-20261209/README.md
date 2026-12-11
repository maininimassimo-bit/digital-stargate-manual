# Mandato di pubblicazione R4 per due generazioni

Il candidato lega il mandato del titolare ai byte del catalogo verificato, alle due catene NTFS, ai due blocchi, al selettore e all'archivio. Le tre ultime fasi pubblicano in ordine selettore, policy Windows e `CURRENT.json`. Ad ogni fase il verificatore controlla la finestra del mandato, il prefisso osservato e l'assenza di prenotazioni nei due registri, con entrambi i blocchi trattenuti e in sola lettura.

Il collaudo ha usato il candidato pubblicato per `state-v2`, i suoi manifest e firme effimere. Ha verificato 24 fasi e 18 rifiuti. Il mandato copre la pubblicazione sotto blocco e respinge un'azione di attivazione. Resta da integrare l'adattatore che rileva sotto custodia le identità e il prefisso effettivi e applica ciascuna fase.

La ricognizione in sola lettura su DSG-Shared ha trovato `CURRENT.json` storico, senza selettore della nuova generazione, senza `state-v2` e senza binding macchina. Il collaudo non ha emesso mandati produttivi e PixInsight è rimasto chiuso.
