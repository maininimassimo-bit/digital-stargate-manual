# BKL-046 — Custodia delle aperture del banco IGAPS

L'adattatore lega lo stream a operazione, richiesta, prenotazione, descrittore e identità del padre. Legge il manifest e i 562 casi in ordine. Ogni risultato viene scritto una sola volta, sincronizzato e riletto. Il sigillo è emesso dopo la rilettura dell'intero inventario e il controllo della custodia. Il servizio non accede al file dei valori attesi e il sigillo non autorizza un rilascio.

Il collaudo usa Node e un ExternalProcess emulato con risposte frammentate. I 562 file coincidono con il precedente calcolo offline. Il verificatore Python confronta i file sigillati con il riferimento separato e verifica 1.124 somme, con errore massimo 1,46 × 10⁻¹¹. Sono respinti alterazione di un risultato, perdita della custodia, prenotazione diversa, caso fuori ordine, chiusura incompleta della pipe e riuso dello stream sigillato.

La custodia proviene da una fixture. Restano il collegamento del servizio alla reale ammissione R4 dell'operazione aperture, il caricamento PJSR, la revisione del pacchetto esatto e la verifica con PixInsight. Nessun avvio o ammissione canonica. NOISE_FLUX/3 resta aperto.