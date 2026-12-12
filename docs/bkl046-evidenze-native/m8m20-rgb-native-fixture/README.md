# BKL-046 — Fixture RGB M8/M20 per il percorso nativo

Da tre pose congelate si ricavano sei ritagli Bayer di 64 × 64 pixel. In ciascuna posa, un ritaglio positivo è scelto per includere clipping introdotto nel blu e contributi grezzi al limite nascosti dal guadagno in rosso e verde. L’altro ritaglio ha una posizione fissa presso l’angolo, come controllo. Il campionamento mirato seleziona esempi per un collaudo di regressione.

Lo ZIP contiene i sei piani Float32 e il manifest con origine, impronte, guadagni e conteggi attesi. Un secondo calcolo scalare in JavaScript ha riprodotto esattamente i 18 gruppi di conteggi ottenuti con NumPy. I ritagli positivi contengono in totale dieci campioni blu al limite senza contributi grezzi al limite. Gli angoli fissi ne contengono zero.

Riproduzione in Node 24. Concatenare rgb-evaluator.js e test-tail.cjs e passare la cartella degli artefatti. pack-fixture.py ricostruisce lo ZIP a partire dagli stessi tre ingressi dello studio RGB e riceve il nuovo percorso dello ZIP come quarto argomento. La fixture usa un modello bilineare e guadagni controllati. Il riscontro nativo in PixInsight resta aperto.
