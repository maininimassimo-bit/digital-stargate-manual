# BKL-046 MARS ZTF v9 — avvio con profilo FilterManager vincolato

Il padre scientifico verifica il profilo prima di comporre lo script e di nuovo subito prima della creazione del processo. Slot, prenotazione e directory del profilo entrano nello stesso script PJSR custodito e sottoposto al controllo di integrità all'avvio. L'assemblatore richiede che slot e prenotazione coincidano con il piano risolto. La verifica di isolamento nello script usa CoreApplication e il canale già attribuito al processo originale. L'host iniettato non può sostituire questa verifica.

Il collaudo del footer attiva un import simulato soltanto dopo esito positivo del padre e verifica stallo sicuro per slot diverso, rifiuto del padre e richiesta prima dell'apertura del canale. Il collaudo del padre scientifico compone lo script tenendo aperti gli otto input effettivi e verifica che sia custodito e che il rifiuto del permesso impedisca qualsiasi creazione di processo.

Il bootstrap qui usa ancora l'host testimone. Restano l'host PJSR effettivo, l'integrazione con l'avvio e la chiusura nativi, la revisione del launcher risultante e l'ammissione R4. Nessuna scienza viene qualificata da questi collaudi.
