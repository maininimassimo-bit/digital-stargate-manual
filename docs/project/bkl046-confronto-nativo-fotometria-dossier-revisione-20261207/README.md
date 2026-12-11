# BKL-046 · Dossier di revisione della fotometria nativa

Il verificatore collega il manifest dei FITS, la codifica, i parametri PSF, il piano per stella, le impronte dei timbri e le magnitudini di riferimento per tutte le 14 visite. Verifica inoltre il collegamento al collaudo con FITS custoditi sotto R4 in replica. Il manifest delle fonti identifica le copie dei componenti esatti dell'ingresso PJSR e del broker. I rapporti originali e i componenti del collaudo rimangono nei rispettivi pacchetti.

Sono stati respinti cinque casi di composizione non valida: codifica maschera associata a un altro FITS, FWHM fasulla, tabella dei timbri riordinata, stella di riferimento mancante e promozione della replica ad ammissione canonica. La ricostruzione ha prodotto byte identici.

Eseguire node verifica.cjs <dossier> legami.json --verify dall'archivio H/K, che contiene le nove fonti vincolate. Il confronto previsto è di parità numerica sul medesimo input. La revisione deve ancora qualificare il broker collegato alla finestra reale, i riscontri di ammissione e rilascio, e il perimetro di valutazione scientifica. Il dossier non è un mandato operativo.