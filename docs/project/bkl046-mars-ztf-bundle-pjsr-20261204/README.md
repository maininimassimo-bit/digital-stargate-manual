# BKL-046 MARS · Libreria PJSR assemblata

La libreria deriva da 12 moduli del fascicolo verificato. L'assemblatore controlla l'impronta di ogni sorgente e isola le dipendenze lessicali dei callback. Espone nove funzioni per Gaia, orientamento, SPFC, modello, trattamento Orion, ricevuta, consenso M20, sequenza e trasporto locale. Il caricamento non chiama API native. Il trasporto espone solo il nome della pipe locale del tentativo.

Due ricostruzioni identiche sono state provate in Node. Il caricamento ha superato un controllo che intercetta accessi a File, ImageWindow e alle classi native PixInsight. Sul bundle assemblato sono stati ripetuti 16 casi SPFC per campo e 11 MGC. Per MGC il collaudo usa il lettore di modello incluso nella libreria con un adattatore simulato.

Il bundle è una libreria candidata. Il caricamento non crea un punto di avvio operativo. Restano da assemblare il chiamante PJSR con i callback di custodia, sigillare il launcher esatto e verificare la chiamata nell'host ammesso. Nessuna esecuzione nativa o ammissione R4. [Fascicolo dei componenti](../bkl046-mars-ztf-fascicolo-componenti-20261204/README.md)
