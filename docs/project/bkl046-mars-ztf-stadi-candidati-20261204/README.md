# BKL-046 MARS · Sequenza candidata Gaia, SPFC e MGC

Il componente lega l'ordine degli stadi all'impronta del fascicolo scientifico, al tentativo e alla prenotazione. Il chiamante deve fornire le operazioni native, il controllo dell'ammissione corrente e la custodia degli artefatti. La procedura è monouso. Ogni callback deve restituire un riscontro con lo stesso ambito.

L'inventario Gaia viene prima di SPFC. Su Orion l'esportazione identità e il trattamento devono essere oggetti distinti. Il modello MGC e il trattamento partono dallo stesso riferimento SPFC verificato. M20 può iniziare dopo la verifica della custodia di Orion. Su M20 l'esito di copertura richiede un motivo nativo verificato in modo indipendente, due snapshot distinti e immutati, e assenza di modello valido e trattamento pubblicato. Un errore generico e uno snapshot alterato producono un esito inconclusivo o inatteso.

Due collaudi in Node hanno dato lo stesso esito. Il caso positivo percorre dieci stadi simulati. Otto errori bloccano le chiamate successive, incluso il passaggio a M20 quando manca la custodia di Orion. Altri due casi restano inconclusivi e il replay è respinto.

La sequenza è un componente per revisione e usa callback simulati nel collaudo. Il fascicolo scientifico è un ingresso del futuro soggetto firmato, che dovrà vincolare questa sequenza, i callback effettivi e l'autorità di esecuzione. Restano da verificare la semantica dei prodotti SPFC e MGC nell'host, le soglie native e il ciclo finale del coordinatore. Nessun avvio PixInsight, richiesta R4 o chiusura scientifica. [Fascicolo scientifico Orion/M20](../bkl046-mars-ztf-soggetto-scientifico-20261204/README.md)
