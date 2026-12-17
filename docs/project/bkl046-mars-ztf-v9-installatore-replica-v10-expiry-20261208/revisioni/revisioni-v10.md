# BKL-046 · Revisione indipendente del caso negativo v10

ARB e RQ hanno approvato il solo riscontro di replica. START ha superato entrambe le verifiche. La prima verifica di CLOSE è passata e la seconda ha restituito ZTF_PROBE_OBSERVER_TIME, 2.203 millisecondi dopo l'ingresso nella fase. Il vault compie il lavoro di firma locale dopo la prima verifica e restituisce la firma soltanto dopo la seconda. Il rifiuto ha impedito la consegna del permesso e il passaggio a RELEASE.

La rilettura protetta successiva al collaudo ha rilevato active.json, byte identici al record acquisito, e il record del processo originale. La prova di uscita e la ricevuta di rilascio sono assenti. Nessun servizio temporaneo risulta residuo. INCOMPLETE è lo stato dell'orchestrazione nominale interrotta dal rifiuto atteso, non l'esito della controprova. Le revisioni si basano sul dossier esportato e sul codice.

Con la v9, i riscontri dimostrano il rifiuto controllato a entrambe le verifiche. La riproduzione nominale sotto carico e l'ammissione canonica restano aperte. PixInsight è rimasto chiuso.

[Riscontro verificato](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/e2945f98e815c4f0cb30e4c549f483fe2a55202c) · [Riesame v9](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/e86a0e748a838c273d28cb8279cfea85397d3e61)