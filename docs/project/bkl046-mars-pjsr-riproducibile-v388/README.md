# BKL-046 MARS PJSR v388

Il preflight completo termina prima della firma e della richiesta al broker. Dopo la firma, anche a ricevuta ottenuta, il controllo finale rilegge soltanto configurazione, manifest, profilo e disponibilità del registro prima di usare la ricevuta. I controlli noti del padre restano in vigore.

Tutti e nove gli scenari sono stati ripetuti a partire da una nuova estrazione su O fisico. Lo ZIP contiene il collaudo nel percorso atteso, il codice R4 con impronta fissata e le dipendenze specifiche della fixture. La prova richiede Windows e i runtime Node e Python. I due riscontri, dall'albero originale e dall'estrazione, coincidono byte per byte. Il caso con preflight rallentato verifica che il controllo completo avvenga una sola volta prima del broker. La deriva rilevata dopo il broker trattiene il nonce e impedisce la riserva.

Il collaudo usa un R4 isolato, un broker simulato e prodotti PixInsight sintetici. Il controllo separato sul registro canonico ha riscontrato la prenotazione ancora trattenuta e zero chiamate al firmatario o al broker. Restano trasporto produttivo, servizio, profilo UIA e prove native.