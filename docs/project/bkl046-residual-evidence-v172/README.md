# BKL-046 · Cattura Drizzle con verifica dell'identità della vista

L'adattatore usa pixelData per un piano mono reale 64 × 64 a 32 bit. Prima di accettare un piano richiede una prova dell'ordine dei byte nello stesso processo, con le tre parole campione 1, −0 e 1/8. La cattura verifica l'identità della vista, salva il piano in un file a creazione esclusiva e rilegge tutti i 16.384 byte. Prima della chiusura ricontrolla identità e digest. Il risultato restituisce anche l'impronta della prova di ordine dei byte per la futura ricevuta.

Il collaudo Node ha verificato un caso riuscito e tredici rifiuti. Fra questi figurano processo o vista estranei, sentinelle invertite, bit per campione o lunghezza errata, destinazione preesistente, byte alterati e sostituzione della vista prima della chiusura. Nessuna vista è stata chiusa durante i rifiuti simulati.

Il programma dipende dall'host per l'identità del processo, la prova di ordine dei byte, l'identità stabile della vista e la scrittura esclusiva. Questi aspetti richiedono ancora l'integrazione con il supervisore R4 e con la ricevuta del componente sequenziale. Nessuna prova su PixInsight e nessuna ammissione sono state effettuate.
