# BKL-046 — Rilettura indipendente del collaudo SCM

Il codice verifica il rapporto del servizio testimone con il nome esatto, il token ristretto in Sessione 0, gli ACK delle due direzioni e il riscontro DPAPI. Dopo il rapporto interroga il database dei servizi in sola lettura. Richiede Win32 1060 e l'assenza della directory di prova. Lo stato 1072 indica che l'eliminazione è ancora pendente. Il servizio canonico deve risultare fermo e disabilitato e PixInsight chiuso. [Semantica DeleteService](https://learn.microsoft.com/en-us/windows/win32/api/winsvc/nf-winsvc-deleteservice)

In DSG-Shared, la prova ha osservato realmente il codice 1060 per un nome di test assente, verificato lo stato canonico e respinto 14 casi simulati. Il riscontro di Sessione 0 presente nella prova positiva è sintetico. La rilettura sostiene la verifica operativa della rimozione e non costituisce un'autorizzazione nativa o un'attestazione crittografica del rapporto.

Eseguire verifica-scm.py senza argomento per la rilettura di stato, oppure con il nome riscontro-SCM-<id>.json prodotto dallo script elevato già fissato. Le due repliche sono identiche. Il riscontro del servizio testimone resta assente.