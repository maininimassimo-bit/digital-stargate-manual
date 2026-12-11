# BKL-046 MARS · Materiale di avvio per il differenziale Orion

Il generatore lega il fascicolo di revisione, il piano, la libreria PJSR, i percorsi custoditi e il contesto R4. Distingue gli ingressi FITS sul K: fisico, gli output su O: e TEMP/TMP su K:. Restituisce in memoria lo script e le impronte che il mandato dovrà indicare. Il chiamante deve fornire i riferimenti già verificati e trattenuti dalla custodia. Il generatore confronta questi riferimenti con il piano e non emette mandati.

Su DSG-Shared, il collaudo ha riletto tre FITS, verificato le dimensioni dei cinque file di catalogo e riletto le impronte dell'eseguibile PixInsight e di quattro DLL. Ha riprodotto lo stesso script in memoria e ne ha verificato la sintassi. Ha respinto lo scambio di un FITS, la directory temporanea errata, un descrittore difforme e un'identità di invocazione riutilizzata.

Il collaudo ha usato dati di autorità simulati e non ha scritto lo script. Prima dell'avvio restano da integrare il verificatore del mandato e la custodia effettiva sotto ammissione R4. [Fascicolo di revisione](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/4a7c884831c58faabd66e3856f38fb4c45c5c576)
