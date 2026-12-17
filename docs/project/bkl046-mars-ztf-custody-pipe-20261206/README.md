# BKL-046 — Custodia NTFS e stadi MARS su pipe Node/Python

Il collaudo esegue il bundle candidato Node senza modifiche e gli trasmette le ricevute emesse dal custode Python tramite una pipe effettiva. I pin arrivano da nove file temporanei mantenuti aperti su NTFS nella VM. Il processo testimone rimane vivo per la durata della sequenza. I byte della baseline M20 e dello snapshot successivo sono identici e i due identificativi sono distinti.

Con ricevute coerenti, la sequenza compie tutti e dieci gli stadi previsti. Il riuso del pin della baseline Orione nel ruolo M20 arresta la sequenza al settimo stadio. Il riuso della baseline M20 come log è respinto al decimo stadio. La perdita di ammissione simulata dopo il primo stadio impedisce ogni callback successivo. In entrambi i casi di riuso viene trasmesso il pin reale già emesso per l'altro ruolo.

Questa replica usa contenuto fittizio, catalogo Gaia e ammissione simulati. La pipe di test usa stdin e stdout. Restano da integrare i pin nel trasporto protetto e nel manifest finale e da verificare la catena nativa con PixInsight e R4. Nessuna chiusura scientifica.
