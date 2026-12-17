# BKL-046 · Interfaccia PJSR per la cattura Drizzle

L'interfaccia prepara una vista mono 3 × 1 nella build 1719 e scrive i campioni 1, −0 e 1/8 con setSamples. Rilegge la rappresentazione da pixelData, verifica la prova dell'ordine dei byte e la affida all'host prima di chiudere la vista testimone. Per ogni uscita Drizzle associa l'impronta di quella prova al piano acquisito.

Il collaudo Node simula le API PJSR su nove scenari. Rifiuta una build diversa, un processo o una vista estranei, la perdita dello zero con segno, un errore di persistenza, una vista sostituita e un host incompleto. In caso di errore la vista interessata resta disponibile per il supervisore. Si riusa l'adattatore di cattura fissato in v172.

La verifica dell'identità stabile delle viste e la creazione esclusiva dei file rimangono responsabilità dell'host. L'SDK installato documenta modalità di creazione che possono troncare un file esistente. Per la prova nativa occorre mantenere il trasporto di scrittura esclusiva già richiesto dal protocollo e qualificarne l'integrazione. Il controllo dello zero con segno sulla build reale resta da eseguire. Nessuna esecuzione PixInsight, ammissione o chiusura scientifica.
