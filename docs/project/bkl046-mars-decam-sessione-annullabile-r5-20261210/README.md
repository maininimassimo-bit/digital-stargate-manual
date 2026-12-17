# Annullamento della sessione amministrativa DECam R5

Il modulo propaga l'annullamento del launcher durante l'intera vita del ponte. Le richieste verificano sia il segnale della sessione sia quello della singola operazione. Un annullamento precedente all'avvio del processo padre lo blocca. Se avviene durante una richiesta, la risposta tardiva viene scartata. Il ponte chiude il proprio processo Python e la pipe.

Su DSG‑Shared, la replica ha annullato una richiesta dopo la ricezione sul server. Il server ha osservato la disconnessione e ha rifiutato l'ingresso SCM simulato. Il collaudo ha anche riprodotto l'annullamento subito dopo il collegamento e verificato che nessuna delle due richieste venga inoltrata.

Il modulo e il ponte devono ancora essere inclusi nella nuova composizione. Il collegamento del controllo di disconnessione ai punti effettivi di ingresso SCM e la verifica della ricevuta trattenuta dopo una chiamata già entrata restano da qualificare.
