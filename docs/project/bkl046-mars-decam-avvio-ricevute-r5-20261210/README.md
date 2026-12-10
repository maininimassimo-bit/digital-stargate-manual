# Avvio amministrativo del firmatario delle ricevute DECam R5

L'ingresso verifica la distribuzione installata, i permessi dei compartimenti, la richiesta, l'autorizzazione e l'attestazione. Registra l'intento prima di chiamare SCM e rilegge la risposta dopo l'arresto. Ripristina il comando di commissioning dopo un arresto verificato. Se l'esito resta incerto, conserva il journal e respinge un nuovo tentativo con la stessa richiesta.

Su DSG‑Shared abbiamo letto lo stato iniziale effettivo dei quattro servizi e collaudato la sequenza con chiamate SCM simulate e journal NTFS reale. La replica ha verificato il rifiuto del token ordinario, il ripristino prima dell'ingresso in SCM e la conservazione dello stato dopo un esito incerto.

Il comando presuppone che il pacchetto sia già installato e che il compartimento protetto contenga l'autorizzazione del ruolo. Il trasferimento dei verdetti indipendenti in quel compartimento e il collaudo con SCM reale restano da qualificare.
