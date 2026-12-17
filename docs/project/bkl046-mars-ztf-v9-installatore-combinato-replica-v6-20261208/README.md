# BKL-046 · Collaudo SCM e Qt in replica, v6 diagnostica

La v6 rileva nel worker SCM di replica le due verifiche per ciascun permesso. Registra numeri di fase e verifica, eventi a vocabolario fisso e millisecondi monotoni. Il worker aggiunge i dati al record terminale della replica. Le scadenze, la verifica delle firme, il controllo dei processi, la sequenza dei permessi e il rifiuto in caso d'errore restano invariati. Nessun contenuto di permesso o chiave è registrato.

Tre controprove con le funzioni del candidato verificano il successo, il rifiuto alla prima o alla seconda verifica e il rifiuto dei tentativi successivi. PlanOnly ha controllato le 25 sorgenti e i 100 file dello staging, tre modificati per questa telemetria di replica.