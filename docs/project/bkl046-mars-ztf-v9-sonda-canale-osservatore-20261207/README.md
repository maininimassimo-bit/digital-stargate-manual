# BKL-046 MARS ZTF v9 — Canale locale dell'osservatore

Il firmatario richiede tre osservazioni sullo stesso named pipe locale Windows.
Entrambi i ruoli confrontano l'identità ottenuta dal kernel con quella del
processo atteso e mantengono il relativo handle. La sessione termina dopo la
conferma della terza risposta.

La replica usa DPAPI con chiavi di prova, processi distinti e richieste di prova
per START, CLOSE e RELEASE. Un'identità del server difforme è respinta. Le
osservazioni con impronta, scadenza, chiave o dati difformi non accedono alla
chiave protetta di prova. Il collegamento riusa il lettore di evidenze live
collaudato separatamente con Qt. Restano il collaudo con entrambi i componenti
insieme e la qualifica del servizio reale in Sessione 0.
