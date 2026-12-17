# BKL-046 · Invio della risposta PJSR al padre

Il produttore serializza la risposta in JSON ASCII, ne calcola la SHA-256 e la trasmette in frame da massimo 2.048 byte. Il padre pubblica gli stessi byte. Il produttore attesta la risposta solo dopo una conferma con la stessa sequenza e impronta.

Il collaudo ha usato il pubblicatore Python effettivo con un oggetto File simulato. Due repliche hanno pubblicato le risposte Orion e M20 in otto frame complessivi, con rilettura identica. I dati sintetici includevano caratteri Unicode e un valore con notazione esponenziale. Il padre verifica e conserva i byte ricevuti per evitare che differenze di serializzazione numerica tra Python e JavaScript cambino l’impronta.

Una conferma con SHA-256 diversa ha impedito l’attestazione. Valori numerici non finiti e risposte troppo grandi sono stati respinti dal produttore prima dell’invio. Restano da qualificare la custodia degli artefatti nativi e la classe File sulla build installata, dopo revisione e ammissione R4. Nessuna elaborazione scientifica.
