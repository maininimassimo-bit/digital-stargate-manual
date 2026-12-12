# BKL-046 — Ingresso PJSR BackgroundNeutralization v609

Il generatore rende un singolo script con direttiva v8-private, il corpo v594 verificato per SHA-256 e un ingresso specifico per operazione e prenotazione. Il codice in PixInsight controlla le impronte di binding e matrice, il numero di build e l'assenza di immagini aperte. Registra avvio e fine, lega il messaggio di console alla sorgente e al record finale e lascia una diagnostica in caso d'errore. La presenza della diagnostica, anche accanto a un record finale, impedisce di considerare conclusa la cattura.

Il collaudo esegue il programma generato in Node dopo la rimozione della direttiva PJSR, usando le API simulate v594. Ha passato i 24 casi previsti, ha respinto cinque condizioni preliminari indipendenti e ha registrato un errore al quarto tentativo di salvataggio senza esito finale.

Prima dell'uso nativo, il padre originale dovrà scrivere il binding solo dopo ammissione R4, generare il nonce, registrare il PID reale di PixInsight e osservare la console e l'uscita dello stesso processo. I record PJSR sono reperti grezzi. Il padre dovrà associarli al processo osservato prima della verifica v607. Lo script non chiude PixInsight né concede un'ammissione.
