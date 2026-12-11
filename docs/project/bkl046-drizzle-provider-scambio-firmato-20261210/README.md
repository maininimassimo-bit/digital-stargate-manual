# BKL-046 | Disponibilità firmata del provider Drizzle

Il controllo ha usato il canale su file esclusivi del
pacchetto Drizzle v5 e un processo operatore separato.
Il provider ha verificato la richiesta di disponibilità
osservando il testimone grafico tramite Computer Use nella
sessione 2 di DSG-Shared. L'operatore ha verificato la
risposta firmata e legata alla richiesta esatta.

Lo scambio è riuscito in 754 e 789 ms nelle due prove.
Il testimone è uscito normalmente. Il tentativo di riusare
lo stesso canale è stato respinto. Con un'iscrizione di
esercizio firmata per una sessione diversa, il provider
ha rifiutato il testimone e l'operatore non ha ricevuto
una conferma valida.

Per riprodurre, importare `probe` da `prova.mjs` in
una sessione Node con Computer Use inizializzato e passare
il client `sky` e l'identificativo Windows della sessione.
Lo script usa chiavi effimere e una directory isolata.
La qualifica operativa resta subordinata a revisioni
autentiche, distribuzione e iscrizione firmate, e ammissione
R4 per la prova scientifica.
