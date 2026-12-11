# BKL-046 — raccordo documentale v93–v389

L'estensione del controllo diretto da v321 raggiunge v294 e porta a 96 le coppie rilette consecutivamente, con 95 collegamenti. Per trovare le versioni precedenti si riusano tre audit GitHub fissati nei byte. Il raccordo confronta i 140 documenti comuni con l'audit v294–v363, i due documenti v270 comuni agli altri due audit e le coppie d'ancoraggio v269 e v294.

I quattro documenti v293–v294 sono stati riletti direttamente. Coincidono sia le impronte del genitore dichiarate in v294 sia il riferimento di ciascun rendiconto al proprio file di conoscenza. La ricostruzione preserva la variante storica di v105 scelta dagli hash del successore. La copertura documentale raccordata è di 297 coppie, da v93 a v389.

Il raccordo verifica l'identità delle fonti degli audit e i punti di sovrapposizione. Per le versioni più vecchie si basa sulle letture dei precedenti audit, senza ripetere tutte le richieste remote. Restano aperti il recupero delle dipendenze storiche e la consegna integrale degli originali. Per riprodurre usare verifica.py e prosegui.py per le due nuove traversate, poi raccorda.py con una nuova directory di lavoro e catena-estesa.json.
