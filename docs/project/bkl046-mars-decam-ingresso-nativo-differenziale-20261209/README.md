# BKL-046 MARS · Libreria PJSR candidata per la sequenza Orion

La libreria riusa le funzioni native SPFC e MGC già fissate e collega il produttore a tre ingressi alla pipe, agli artefatti e alle conferme del padre. Il punto d'ingresso accetta l'operazione candidata `BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001`. Prima di aprire la pipe verifica il descrittore e le impronte di CURRENT, active, acquired e original fornite dal launcher. Confronta il FILETIME del genitore come testo e ripete i controlli durante le richieste.

Su DSG-Shared, il collaudo ha caricato la libreria assemblata, riletto i tre FITS congelati e percorso tutti gli stadi con API PixInsight simulate. Ha respinto un FILETIME diverso di una sola unità, un CURRENT alterato e una conferma di passaggio riferita a una risposta diversa. L'assemblaggio viene ripetuto e confrontato byte per byte.

La libreria contiene il punto d'ingresso da collegare al launcher e non lo invoca automaticamente. Restano da verificare il mandato e la generazione R4, poi da qualificare la libreria nella build installata con un avvio ammesso. [Padre integrato](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/f7474f59ab26f22ff154ecfb1bf959140dce7f31)
