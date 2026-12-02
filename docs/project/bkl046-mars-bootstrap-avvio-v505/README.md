# Qualifica dell'avvio unico del bootstrap MARS

Il contratto collega il primo avvio al deployment v504, al boot 24, alla configurazione v494 e al marker durevole. La pubblicazione terminale attesta il PID osservato in sessione 0, l'ordine temporale delle due scritture, le impronte del bundle e della chiave pubblica e la custodia R4.

Il collaudo ha usato il verificatore del servizio effettivo con dati sintetici e SCM simulato. Ha respinto il PID difforme, il risultato tardivo, il bundle difforme e l'interruzione dopo il marker. Il marker esistente impedisce un altro avvio automatico.

Resta l'adattatore di produzione con i controlli SCM, i lock e le letture da handle. Il contratto non apre il bundle DPAPI, non avvia il servizio e non ammette o avvia PixInsight.