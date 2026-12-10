# Dispatcher SCM per le ricevute DECam R5

Il dispatcher legge una richiesta e la relativa autorizzazione dal compartimento del ruolo. Verifica le impronte e l'attestazione prima di invocare il worker. Il worker accetta soltanto l'operazione prevista per quel servizio. Il registro NTFS marca in modo esclusivo ogni corpo da firmare e verifica che l'autorizzazione sia ancora valida. La risposta viene riletta dopo la pubblicazione atomica.

Su DSG‑Shared abbiamo verificato la pubblicazione e il registro su NTFS. Sono stati respinti il riuso dopo una nuova apertura del registro, l'autorizzazione assente, alterata o scaduta, l'attestazione assente e una risposta arrivata dopo l'annullamento.

Resta da collegare il compartimento delle autorizzazioni alla fonte autenticata degli esiti indipendenti e da qualificare la distribuzione protetta in Sessione 0. I collaudi hanno simulato la chiamata del worker. Nessuna chiave di produzione è stata aperta.
